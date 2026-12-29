#!/usr/bin/env python3
"""Extract PSD/PSB layers as PNG files and write a Spine 3.8 JSON skeleton."""
from __future__ import annotations
import argparse, json, re, shutil, tempfile, zipfile
from pathlib import Path
from typing import Any
from psd_tools import PSDImage

TAG_RE = re.compile(r"\[\s*(bone|slot|skin|ignore)\s*(?::\s*([^\]]*))?\]", re.I)
INVALID = re.compile(r'[\\/:*?"<>|\x00-\x1f]')

def parse_layer_name(raw: str) -> tuple[str, dict[str, str]]:
    tags: dict[str, str] = {}
    def replace(match: re.Match[str]) -> str:
        tags[match.group(1).lower()] = (match.group(2) or "").strip()
        return ""
    return TAG_RE.sub(replace, raw or "").strip() or "layer", tags

def safe_name(value: str) -> str:
    return INVALID.sub("_", value).strip(" .") or "layer"

def layer_image(layer: Any):
    """Get this layer's own RGBA pixels, never its composited appearance."""
    image = layer.topil()
    return image.convert("RGBA") if image is not None else None

def convert_psd(source: Path, output_dir: Path) -> dict[str, Any]:
    if source.suffix.lower() not in {".psd", ".psb"}:
        raise ValueError("Input must be a .psd or .psb file")
    psd = PSDImage.open(source)
    canvas_w, canvas_h = int(psd.width), int(psd.height)
    if canvas_w <= 0 or canvas_h <= 0:
        raise ValueError("PSD canvas dimensions are invalid")
    output_dir.mkdir(parents=True, exist_ok=True)
    images_dir = output_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    bones = [{"name": "root"}]
    bone_names = {"root"}
    slots, layer_manifest, used_filenames, skipped = [], [], set(), []
    skin_attachments: dict[str, dict[str, dict[str, Any]]] = {}

    def unique_name(raw: str) -> str:
        base, candidate, number = safe_name(raw), safe_name(raw), 2
        while candidate in used_filenames:
            candidate, number = f"{base}-{number}", number + 1
        used_filenames.add(candidate)
        return candidate

    def walk(group: Any, parent_bone="root", inherited_visible=True,
             inherited_opacity=1.0, parent_path=()):
        for layer in reversed(list(group)):  # PSD top-to-bottom; Spine draw order bottom-to-top
            raw_name = getattr(layer, "name", "") or "layer"
            name, tags = parse_layer_name(raw_name)
            visible = inherited_visible and bool(getattr(layer, "visible", True))
            opacity = inherited_opacity * float(getattr(layer, "opacity", 255)) / 255.0
            path = parent_path + (raw_name,)
            if not visible or "ignore" in tags:
                skipped.append("/".join(path))
                continue
            is_group = bool(getattr(layer, "is_group", lambda: False)())
            current_bone = parent_bone
            if is_group:
                if "bone" in tags:
                    requested = safe_name(tags["bone"] or name)
                    bone_name, suffix = requested, 2
                    while bone_name in bone_names:
                        bone_name, suffix = f"{requested}-{suffix}", suffix + 1
                    left, top, right, bottom = (float(v) for v in layer.bbox)
                    bx = (left + right) / 2.0 - canvas_w / 2.0
                    by = canvas_h / 2.0 - (top + bottom) / 2.0
                    bones.append({"name": bone_name, "parent": parent_bone,
                                  "x": round(bx, 4), "y": round(by, 4)})
                    bone_names.add(bone_name)
                    current_bone = bone_name
                walk(layer, current_bone, visible, opacity, path)
                continue

            image = layer_image(layer)
            if image is None or image.width <= 0 or image.height <= 0:
                skipped.append("/".join(path) + " (no raster pixels)")
                continue
            left, top, right, bottom = (int(v) for v in layer.bbox)
            filename = unique_name(name)
            image.save(images_dir / f"{filename}.png", format="PNG", optimize=True)
            slot_name = safe_name(tags.get("slot") or name)
            if any(s["name"] == slot_name for s in slots):
                slot_name = f"{slot_name}-{len(slots)+1}"
            skin_name = safe_name(tags.get("skin") or "default")
            cx, cy = left + image.width / 2.0, top + image.height / 2.0
            alpha = max(0, min(255, round(opacity * 255)))
            slots.append({"name": slot_name, "bone": current_bone,
                          "attachment": filename, "color": f"ffffff{alpha:02x}"})
            attachment = {
                "type": "region", "name": filename, "path": filename,
                "x": round(cx - canvas_w / 2.0, 4),
                "y": round(canvas_h / 2.0 - cy, 4),
                "width": int(image.width), "height": int(image.height)
            }
            skin_attachments.setdefault(skin_name, {}).setdefault(slot_name, {})[filename] = attachment
            layer_manifest.append({
                "name": raw_name, "path": list(path), "png": f"images/{filename}.png",
                "x": left, "y": top, "width": image.width, "height": image.height,
                "opacity": round(opacity, 6), "visible": visible,
                "bone": current_bone, "slot": slot_name, "skin": skin_name,
                "blend_mode": str(getattr(layer, "blend_mode", "normal"))
            })

    walk(psd)
    if not slots:
        raise ValueError("PSD contains no visible raster layers with pixel data")
    skins = [{"name": skin, "attachments": attachments}
             for skin, attachments in skin_attachments.items()]
    skeleton = {
        "skeleton": {"hash": "", "spine": "3.8.99", "width": canvas_w,
                     "height": canvas_h, "images": "./images/"},
        "bones": bones, "slots": slots, "skins": skins, "animations": {}
    }
    (output_dir / f"{safe_name(source.stem)}.json").write_text(
        json.dumps(skeleton, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {
        "source": source.name, "canvas": {"width": canvas_w, "height": canvas_h},
        "exported_layers": len(layer_manifest), "skipped_layers": skipped,
        "layers": layer_manifest,
        "notes": [
            "Each PNG contains the individual layer's own RGBA pixels.",
            "Layer pixels are not flattened, filtered, composited or alpha-cropped.",
            "Groups tagged [bone] become Spine bones.",
            "Layer and ancestor opacity is represented as Spine slot alpha.",
            "Effects, adjustment layers and clipping appearance are not baked into PNGs."
        ]
    }
    (output_dir / "layers_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest

def make_archive(output_dir: Path, archive: Path) -> None:
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for item in sorted(output_dir.rglob("*")):
            if item.is_file():
                bundle.write(item, item.relative_to(output_dir).as_posix())

def main() -> int:
    parser = argparse.ArgumentParser(description="PSD/PSB layers to Spine JSON + PNG ZIP")
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--zip", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="spine-psd-") as tmp:
        staging = Path(tmp) / "package"
        manifest = convert_psd(args.input, staging)
        args.output.mkdir(parents=True, exist_ok=True)
        for item in staging.iterdir():
            target = args.output / item.name
            if item.is_dir(): shutil.copytree(item, target, dirs_exist_ok=True)
            else: shutil.copy2(item, target)
        make_archive(staging, args.zip or args.output.with_suffix(".zip"))
    print(json.dumps({"ok": True, **manifest}, ensure_ascii=False))
    return 0
if __name__ == "__main__":
    raise SystemExit(main())

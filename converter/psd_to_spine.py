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
    # Treat PSD names as labels, never as filesystem paths.
    leaf = (value or "").replace(chr(92), "/").split("/")[-1]
    return INVALID.sub("_", leaf).strip(" ._") or "layer"

def layer_image(layer: Any):
    """Read this layer's own stored RGBA pixels, not its composite."""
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
    images_dir, masks_dir = output_dir / "images", output_dir / "masks"
    images_dir.mkdir(parents=True, exist_ok=True)
    masks_dir.mkdir(parents=True, exist_ok=True)

    bones: list[dict[str, Any]] = [{"name": "root"}]
    bone_names = {"root"}
    bone_world = {"root": (0.0, 0.0)}
    slots: list[dict[str, Any]] = []
    skin_attachments: dict[str, dict[str, dict[str, Any]]] = {}
    layer_manifest: list[dict[str, Any]] = []
    used_filenames: set[str] = set()
    skipped: list[str] = []

    def unique_name(raw: str) -> str:
        base = safe_name(raw)
        candidate, number = base, 2
        while candidate in used_filenames:
            candidate, number = f"{base}-{number}", number + 1
        used_filenames.add(candidate)
        return candidate

    def walk(group: Any, parent_bone: str = "root",
             inherited_visible: bool = True, inherited_opacity: float = 1.0,
             parent_path: tuple[str, ...] = ()) -> None:
        # psd-tools 1.8+ exposes children in stable bottom-to-top document order.
        for layer in group:
            raw_name = getattr(layer, "name", "") or "layer"
            name, tags = parse_layer_name(raw_name)
            visible = inherited_visible and bool(getattr(layer, "visible", True))
            layer_opacity = float(getattr(layer, "opacity", 255)) / 255.0
            effective_opacity = inherited_opacity * layer_opacity
            path = parent_path + (raw_name,)
            left, top, right, bottom = (int(v) for v in layer.bbox)
            is_group = bool(getattr(layer, "is_group", lambda: False)())
            is_clipped = bool(getattr(layer, "clipping", False))
            has_mask = bool(getattr(layer, "has_mask", lambda: False)())
            has_effects = bool(getattr(layer, "has_effects", lambda: False)())
            has_vector_mask = bool(getattr(layer, "has_vector_mask", lambda: False)())

            if not visible or "ignore" in tags:
                skipped.append("/".join(path))
                continue

            current_bone = parent_bone
            if is_group:
                if "bone" in tags:
                    requested = safe_name(tags["bone"] or name)
                    bone_name, suffix = requested, 2
                    while bone_name in bone_names:
                        bone_name, suffix = f"{requested}-{suffix}", suffix + 1
                    world_x = (left + right) / 2.0 - canvas_w / 2.0
                    world_y = canvas_h / 2.0 - (top + bottom) / 2.0
                    parent_x, parent_y = bone_world[parent_bone]
                    bones.append({
                        "name": bone_name, "parent": parent_bone,
                        "x": round(world_x - parent_x, 4),
                        "y": round(world_y - parent_y, 4)
                    })
                    bone_names.add(bone_name)
                    bone_world[bone_name] = (world_x, world_y)
                    current_bone = bone_name
                layer_manifest.append({
                    "name": raw_name, "path": list(path), "kind": getattr(layer, "kind", "group"),
                    "is_group": True, "x": left, "y": top, "width": right-left,
                    "height": bottom-top, "visible": visible,
                    "opacity": round(effective_opacity, 6), "blend_mode": str(getattr(layer, "blend_mode", "normal")),
                    "has_mask": has_mask, "has_vector_mask": has_vector_mask,
                    "has_effects": has_effects, "clipping": is_clipped,
                    "bone": current_bone
                })
                walk(layer, current_bone, visible, effective_opacity, path)
                continue

            image = layer_image(layer)
            if image is None or image.width <= 0 or image.height <= 0:
                skipped.append("/".join(path) + " (no raster pixels)")
                continue

            filename = unique_name(name)
            png_rel = f"images/{filename}.png"
            image.save(output_dir / png_rel, format="PNG", optimize=True)

            mask_rel = None
            mask = getattr(layer, "mask", None)
            if mask is not None:
                mask_image = mask.topil()
                if mask_image is not None:
                    mask_filename = f"{filename}-mask.png"
                    mask_image.save(masks_dir / mask_filename, format="PNG", optimize=True)
                    mask_rel = f"masks/{mask_filename}"

            slot_name = safe_name(tags.get("slot") or name)
            if any(slot["name"] == slot_name for slot in slots):
                slot_name = f"{slot_name}-{len(slots)+1}"
            skin_name = safe_name(tags.get("skin") or "default")
            center_x = left + image.width / 2.0
            center_y = top + image.height / 2.0
            bone_x, bone_y = bone_world[current_bone]
            attachment_x = center_x - canvas_w / 2.0 - bone_x
            attachment_y = canvas_h / 2.0 - center_y - bone_y
            alpha = max(0, min(255, round(effective_opacity * 255)))

            slots.append({
                "name": slot_name, "bone": current_bone,
                "attachment": filename, "color": f"ffffff{alpha:02x}"
            })
            attachment = {
                "type": "region", "name": filename, "path": filename,
                "x": round(attachment_x, 4), "y": round(attachment_y, 4),
                "width": int(image.width), "height": int(image.height)
            }
            skin_attachments.setdefault(skin_name, {}).setdefault(slot_name, {})[filename] = attachment

            layer_manifest.append({
                "name": raw_name, "path": list(path), "kind": getattr(layer, "kind", "pixel"),
                "is_group": False, "png": png_rel, "mask_png": mask_rel,
                "x": left, "y": top, "width": int(image.width), "height": int(image.height),
                "opacity": round(effective_opacity, 6), "own_opacity": round(layer_opacity, 6),
                "visible": visible, "blend_mode": str(getattr(layer, "blend_mode", "normal")),
                "clipping": is_clipped, "has_mask": has_mask,
                "has_vector_mask": has_vector_mask, "has_effects": has_effects,
                "bone": current_bone, "slot": slot_name, "skin": skin_name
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
        "exported_layers": sum(not item.get("is_group", False) for item in layer_manifest),
        "groups": sum(bool(item.get("is_group")) for item in layer_manifest),
        "skipped_layers": skipped, "layers": layer_manifest,
        "notes": [
            "PNG files are exported from each layer's own topil() pixel data; layer.composite() is not called.",
            "PNG source alpha is preserved; alpha is not cropped or flattened.",
            "Layer masks are exported separately under masks/ and described in this manifest.",
            "PSD layer opacity and ancestor group opacity are represented by Spine slot alpha.",
            "Layer effects, vector-mask rendering, clipping appearance and adjustment-layer results are not baked into PNGs."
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

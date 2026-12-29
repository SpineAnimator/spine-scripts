(() => {
  "use strict";
  const input = document.querySelector("#file");
  const drop = document.querySelector("#drop");
  const button = document.querySelector("#start");
  const status = document.querySelector("#status");
  const progress = document.querySelector("#progress");
  const MAX_BYTES = 90 * 1024 * 1024;
  let selected = null;

  function report(message) { status.textContent = message; }
  function choose(file) {
    selected = file || null;
    const valid = selected && /\.(psd|psb)$/i.test(selected.name) &&
      selected.size >= 26 && selected.size <= MAX_BYTES;
    button.disabled = !valid;
    if (!selected) report("Ожидание файла.");
    else if (!/\.(psd|psb)$/i.test(selected.name)) report("Нужен файл PSD или PSB.");
    else if (selected.size > MAX_BYTES) report("Файл больше лимита 90 MiB.");
    else if (selected.size < 26) report("Файл пуст или повреждён.");
    else report(selected.name + " — готов к загрузке.");
  }

  input.addEventListener("change", () => choose(input.files && input.files[0]));
  for (const eventName of ["dragenter", "dragover"]) {
    drop.addEventListener(eventName, event => {
      event.preventDefault();
      drop.classList.add("drag");
    });
  }
  for (const eventName of ["dragleave", "drop"]) {
    drop.addEventListener(eventName, event => {
      event.preventDefault();
      drop.classList.remove("drag");
    });
  }
  drop.addEventListener("drop", event => {
    const file = event.dataTransfer && event.dataTransfer.files[0];
    choose(file);
  });

  button.addEventListener("click", () => {
    if (!selected || button.disabled) return;
    button.disabled = true;
    input.disabled = true;
    progress.hidden = false;
    progress.value = 0;
    report("Загрузка файла на сервер…");
    const data = new FormData();
    data.append("file", selected, selected.name);
    const apiRoot = String(window.SPINE_CONVERTER_API || "").replace(/\/+$/, "");
    const request = new XMLHttpRequest();
    request.open("POST", apiRoot + "/api/convert");
    request.responseType = "blob";
    request.upload.addEventListener("progress", event => {
      if (event.lengthComputable) {
        progress.value = Math.round(event.loaded / event.total * 75);
        report("Загрузка: " + Math.round(event.loaded / event.total * 100) + "%");
      }
    });
    request.addEventListener("load", async () => {
      if (request.status < 200 || request.status >= 300) {
        let message = "HTTP " + request.status;
        try {
          const body = JSON.parse(await request.response.text());
          message = body.detail || body.error || message;
        } catch {}
        report("Ошибка конвертации: " + message);
        button.disabled = false;
        input.disabled = false;
        return;
      }
      progress.value = 100;
      const url = URL.createObjectURL(request.response);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = selected.name.replace(/\.(psd|psb)$/i, "") + "-spine.zip";
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
      report("Готово. ZIP-архив скачан.");
      button.disabled = false;
      input.disabled = false;
    });
    request.addEventListener("error", () => {
      report("Не удалось связаться с сервером конвертации.");
      button.disabled = false;
      input.disabled = false;
    });
    request.addEventListener("abort", () => {
      report("Загрузка отменена.");
      button.disabled = false;
      input.disabled = false;
    });
    request.send(data);
  });
})();

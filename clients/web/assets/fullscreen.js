"use strict";

// Full document keeps report dialogs and editing controls available in fullscreen.
function bindViewerFullscreen(doc) {
  const button = doc.getElementById("fullscreenViewer");
  const status = doc.getElementById("fullscreenStatus");
  let busy = false;
  function sync() {
    const active = doc.fullscreenElement === doc.documentElement;
    doc.documentElement.classList.toggle("viewer-fullscreen", active);
    button.textContent = active ? "⛶ Thu nhỏ · Esc" : "⛶ Phóng to ảnh";
    button.setAttribute("aria-pressed", String(active));
    status.textContent = active ? "Nhấn Esc để trở lại. CT và mask được giữ nguyên." : "";
  }
  // The control sits inside the viewport: do not let its pointer event paint,
  // pan, probe or erase the image underneath it.
  button.addEventListener("pointerdown", event => event.stopPropagation());
  button.addEventListener("click", async () => {
    if (busy) return;
    if (!doc.documentElement.requestFullscreen || !doc.exitFullscreen) {
      status.textContent = "Trình duyệt chưa hỗ trợ nút này. Có thể dùng F11 trên Chrome/Edge.";
      return;
    }
    busy = true; button.disabled = true;
    try {
      if (doc.fullscreenElement) await doc.exitFullscreen();
      else await doc.documentElement.requestFullscreen();
      sync();
    } catch (_) {
      sync();
      status.textContent = "Không mở được toàn màn hình. Hãy thử lại hoặc dùng F11.";
    } finally { busy = false; button.disabled = false; }
  });
  doc.addEventListener("fullscreenchange", sync);
  sync();
}
if (typeof document !== "undefined") bindViewerFullscreen(document);
if (typeof module !== "undefined") module.exports = {bindViewerFullscreen};

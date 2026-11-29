(() => {
  const line = document.getElementById("coach-caption");
  if (!line) return;
  window.ptCaptions = {
    show(id, text) {
      line.dataset.cueId = String(id);
      line.textContent = text;
      line.hidden = false;
    },
    clear(id) {
      if (id !== undefined && line.dataset.cueId !== String(id)) return;
      line.hidden = true;
      line.textContent = "";
      delete line.dataset.cueId;
    },
  };
})();

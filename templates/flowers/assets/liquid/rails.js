for (const viewport of document.querySelectorAll(".carousel-viewport")) {
  const track = viewport.querySelector(".carousel-track");
  const controls = [...viewport.querySelectorAll("[data-step]")];
  const meter = viewport.parentElement.querySelector(".progress-fill");
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  function reflect() {
    const limit = track.scrollWidth - track.clientWidth;
    for (const button of controls) {
      button.hidden = limit < 2;
      button.disabled = Number(button.dataset.step) < 0 ? track.scrollLeft < 2 : track.scrollLeft > limit - 2;
    }
    meter.style.transform = "translateX(" + (limit > 0 ? 100 * track.scrollLeft / limit : 0) + "%)";
  }
  for (const button of controls) {
    button.addEventListener("click", () => {
      const first = track.children[0], second = track.children[1];
      const width = second.offsetLeft - first.offsetLeft;
      track.scrollBy({left: Number(button.dataset.step) * width, behavior: reduced.matches ? "auto" : "smooth"});
    });
  }
  track.addEventListener("scroll", reflect, {passive: true});
  new ResizeObserver(reflect).observe(track);
  reflect();
}

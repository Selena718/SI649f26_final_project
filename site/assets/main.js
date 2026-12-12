// This file loads the charts and updates the page.
(function () {
  const opts = {
    renderer: "svg",
    actions: { export: true, source: false, compiled: false, editor: false },
    tooltip: { theme: "custom" },
  };

  document.querySelectorAll("[data-vis]").forEach((el) => {
    const name = el.dataset.vis;
    el.classList.add("loading");
    el.setAttribute("role", "figure");
    if (el.dataset.label) el.setAttribute("aria-label", el.dataset.label);
    // Link each chart to its text description, read by screen readers.
    if (el.dataset.desc) el.setAttribute("aria-describedby", el.dataset.desc);
    vegaEmbed(el, `charts/${name}.json`, opts)
      .then(() => el.classList.remove("loading"))
      .catch((err) => {
        el.classList.remove("loading");
        el.innerHTML = `<p class="vis-error">This chart could not load (${name}). Try reloading the page.<br><small>${err}</small></p>`;
        console.error(name, err);
      });
  });

  // The bar tracks reading progress.
  const bar = document.querySelector(".progress span");
  const onScroll = () => {
    const h = document.documentElement;
    const p = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight);
    if (bar) bar.style.width = `${(p * 100).toFixed(1)}%`;
  };
  document.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Sections appear as they enter view.
  if ("IntersectionObserver" in window && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const targets = document.querySelectorAll(".article > section, .article > p, figure.vis");
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    targets.forEach((t) => { t.classList.add("reveal"); io.observe(t); });
  }
})();

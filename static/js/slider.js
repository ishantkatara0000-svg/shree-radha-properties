document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".testimonial-slider").forEach((slider) => {
    let index = 0;
    const items = Array.from(slider.children);
    if (items.length < 2 || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    window.setInterval(() => {
      index = (index + 1) % items.length;
      const target = items[index];
      const left = target.offsetLeft - (slider.clientWidth - target.clientWidth) / 2;
      slider.scrollTo({ left, behavior: "smooth" });
    }, 4200);
  });
});

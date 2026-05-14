document.addEventListener("DOMContentLoaded", () => {
  const nav = document.querySelector("[data-nav]");
  const scrollTop = document.querySelector(".scroll-top");
  const heroMedia = document.querySelector(".hero-media");

  const revealObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) entry.target.classList.add("visible");
      });
    },
    { threshold: 0.12 }
  );

  document.querySelectorAll(".reveal").forEach((item) => revealObserver.observe(item));

  const animateCounter = (counter) => {
    const target = Number(counter.dataset.count || 0);
    let current = 0;
    const step = Math.max(1, Math.ceil(target / 64));
    const timer = window.setInterval(() => {
      current += step;
      if (current >= target) {
        counter.textContent = `${target}+`;
        window.clearInterval(timer);
      } else {
        counter.textContent = current;
      }
    }, 22);
  };

  const counterObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting && !entry.target.dataset.done) {
        entry.target.dataset.done = "true";
        animateCounter(entry.target);
      }
    });
  });

  document.querySelectorAll("[data-count]").forEach((counter) => counterObserver.observe(counter));

  let ticking = false;
  const updateScrollUi = () => {
    const y = window.scrollY;
    scrollTop?.classList.toggle("show", y > 500);
    nav?.classList.toggle("scrolled", y > 24);
    if (heroMedia && window.innerWidth > 900) {
      heroMedia.style.transform = `scale(1.04) translateY(${Math.min(y * 0.08, 34)}px)`;
    }
    ticking = false;
  };

  window.addEventListener(
    "scroll",
    () => {
      if (!ticking) {
        window.requestAnimationFrame(updateScrollUi);
        ticking = true;
      }
    },
    { passive: true }
  );
  updateScrollUi();
});

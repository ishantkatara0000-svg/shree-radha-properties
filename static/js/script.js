document.addEventListener("DOMContentLoaded", () => {
  const nav = document.querySelector("[data-nav]");
  const navToggle = document.querySelector(".nav-toggle");
  const navLinks = document.querySelector(".nav-links");
  const themeToggle = document.querySelector(".theme-toggle");
  const scrollTop = document.querySelector(".scroll-top");
  const heroMedia = document.querySelector(".hero-media");

  if (localStorage.getItem("srk-theme") === "light") {
    document.body.classList.add("light");
  }

  const closeMenu = () => {
    navLinks?.classList.remove("open");
    navToggle?.setAttribute("aria-expanded", "false");
  };

  navToggle?.addEventListener("click", () => {
    const isOpen = navLinks?.classList.toggle("open");
    navToggle.setAttribute("aria-expanded", String(Boolean(isOpen)));
  });

  navLinks?.querySelectorAll("a").forEach((link) => link.addEventListener("click", closeMenu));

  themeToggle?.addEventListener("click", () => {
    document.body.classList.toggle("light");
    localStorage.setItem("srk-theme", document.body.classList.contains("light") ? "light" : "dark");
  });

  document.querySelectorAll(".share-btn").forEach((button) => {
    button.addEventListener("click", async () => {
      const card = button.closest(".property-card");
      const title = card?.querySelector("h3")?.textContent || "Property";
      const text = `${title} - Shree Radha Kripa Properties`;
      try {
        if (navigator.share) {
          await navigator.share({ title, text, url: window.location.href });
        } else {
          await navigator.clipboard.writeText(window.location.href);
          button.textContent = "Copied";
          setTimeout(() => (button.textContent = "Share"), 1400);
        }
      } catch (error) {
        button.textContent = "Share";
      }
    });
  });

  document.querySelectorAll(".fav").forEach((button) => {
    button.addEventListener("click", () => {
      button.classList.toggle("active");
      button.textContent = button.classList.contains("active") ? "♥" : "♡";
    });
  });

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

  scrollTop?.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

  const lightbox = document.querySelector(".lightbox");
  const lightboxImage = lightbox?.querySelector("img");
  const closeLightbox = lightbox?.querySelector("button");

  const hideLightbox = () => {
    lightbox?.classList.remove("open");
    lightbox?.setAttribute("aria-hidden", "true");
  };

  document.querySelectorAll(".lightbox-img").forEach((image) => {
    image.addEventListener("click", () => {
      if (!lightbox || !lightboxImage) return;
      lightboxImage.src = image.src;
      lightbox.classList.add("open");
      lightbox.setAttribute("aria-hidden", "false");
    });
  });

  closeLightbox?.addEventListener("click", hideLightbox);
  lightbox?.addEventListener("click", (event) => {
    if (event.target === lightbox) hideLightbox();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      hideLightbox();
      closeMenu();
    }
  });

  const imageInput = document.querySelector(".image-input");
  const preview = document.querySelector("[data-upload-preview]");
  imageInput?.addEventListener("change", () => {
    const file = imageInput.files?.[0];
    if (!file || !preview) return;
    const imageUrl = URL.createObjectURL(file);
    preview.innerHTML = `<img src="${imageUrl}" alt="Selected property image preview">`;
  });
});

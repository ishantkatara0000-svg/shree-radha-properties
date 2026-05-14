(() => {
  if ("scrollRestoration" in window.history) {
    window.history.scrollRestoration = "manual";
  }

  const forceTopOnInitialLoad = () => {
    document.documentElement.classList.add("is-restoring-scroll");
    window.scrollTo({ top: 0, left: 0, behavior: "auto" });
    window.requestAnimationFrame(() => {
      window.scrollTo(0, 0);
      document.documentElement.classList.remove("is-restoring-scroll");
    });
  };

  window.addEventListener("pageshow", forceTopOnInitialLoad, { once: true });
  window.addEventListener("load", forceTopOnInitialLoad, { once: true });
})();

document.addEventListener("DOMContentLoaded", () => {
  const navToggle = document.querySelector(".nav-toggle");
  const navLinks = document.querySelector(".nav-links");
  const themeToggle = document.querySelector(".theme-toggle");
  const scrollTop = document.querySelector(".scroll-top");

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
});

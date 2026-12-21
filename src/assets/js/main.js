(() => {
  "use strict";

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function initNavigation() {
    const toggleBtn = document.querySelector(".menu-btn");
    const navOverlay = document.getElementById("nav-overlay");
    if (!toggleBtn || !navOverlay) return;

    const setOpen = (isOpen) => {
      document.body.classList.toggle("nav-active", isOpen);
      toggleBtn.setAttribute("aria-expanded", String(isOpen));
      toggleBtn.setAttribute("aria-label", isOpen ? "Close navigation menu" : "Open navigation menu");
      navOverlay.setAttribute("aria-hidden", String(!isOpen));
      if (isOpen) {
        const firstLink = navOverlay.querySelector("a");
        if (firstLink) firstLink.focus({ preventScroll: true });
      }
    };

    toggleBtn.addEventListener("click", () => {
      setOpen(!document.body.classList.contains("nav-active"));
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && document.body.classList.contains("nav-active")) {
        setOpen(false);
        toggleBtn.focus();
      }
    });

    navOverlay.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => setOpen(false));
    });
  }

  function initTextFx() {
    if (reducedMotion) {
      document.querySelectorAll(".txt-fx").forEach((el) => el.classList.add("is-visible"));
      return;
    }

    document.querySelectorAll(".txt-fx").forEach((el) => {
      const original = el.textContent.trim();
      if (!original) return;
      el.setAttribute("aria-label", original);

      const words = original.split(/\s+/);
      let count = 0;
      const delay = 120;
      const stagger = 10;

      const escChar = (ch) =>
        ch === "&" ? "&amp;" : ch === "<" ? "&lt;" : ch === ">" ? "&gt;" : ch === '"' ? "&quot;" : ch;

      const htmlWords = words.map((word) => {
        const letters = Array.from(word)
          .map((ch) => {
            const span = `<span class="letter" aria-hidden="true" style="transition-delay:${delay + stagger * count}ms">${escChar(ch)}</span>`;
            count += 1;
            return span;
          })
          .join("");
        count += 1;
        return `<span class="word" aria-hidden="true">${letters}</span>`;
      });

      el.innerHTML = htmlWords.join(`<span class="letter" aria-hidden="true" style="transition-delay:${delay}ms">&nbsp;</span>`);
      // Only trigger immediately if NOT inside a scroll-reveal container or Swiper slide
      if (!el.closest("[data-reveal]") && !el.closest(".swiper-slide")) {
        requestAnimationFrame(() => el.classList.add("is-visible"));
      }
    });
  }

  function initScrollReveal() {
    const items = document.querySelectorAll("[data-reveal]");
    if (!items.length) return;

    items.forEach((el) => {
      const d = el.dataset.revealDelay;
      if (d) el.style.transitionDelay = `${d}ms`;
    });

    if (reducedMotion || !("IntersectionObserver" in window)) {
      items.forEach((el) => el.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
          } else {
            entry.target.classList.remove("is-visible");
          }
        });
      },
      { threshold: 0.04, rootMargin: "0px 0px -35px 0px" }
    );

    items.forEach((el) => observer.observe(el));
  }

  function initSliders() {
    if (typeof window.Swiper !== "function") return;

    const bannerEl = document.querySelector(".banner-slider");
    const bannerNavEl = document.querySelector(".banner-nav-slider");
    const imageSliderEl = document.querySelector(".image-slider");

    if (bannerEl && bannerNavEl) {
      const navSwiper = new window.Swiper(bannerNavEl, {
        slidesPerView: "auto",
        spaceBetween: 16,
        watchSlidesProgress: true,
        breakpoints: {
          768: { spaceBetween: 28 },
          1200: { spaceBetween: 38 },
        },
      });

      const bannerOptions = {
        slidesPerView: 1,
        autoHeight: true,
        speed: reducedMotion ? 0 : 750,
        thumbs: { swiper: navSwiper },
      };

      if (!reducedMotion) {
        bannerOptions.autoplay = {
          delay: 6500,
          pauseOnMouseEnter: true,
          disableOnInteraction: true,
        };
      }

      const bannerSwiper = new window.Swiper(bannerEl, bannerOptions);

      if (imageSliderEl) {
        const bgSwiper = new window.Swiper(imageSliderEl, {
          slidesPerView: 1,
          effect: "fade",
          fadeEffect: { crossFade: true },
          roundLengths: true,
          speed: reducedMotion ? 0 : 750,
          allowTouchMove: false,
        });
        bannerSwiper.on("slideChange", () => {
          bgSwiper.slideTo(bannerSwiper.activeIndex);
        });
      }
    }

    const portfolioEl = document.querySelector(".portfolio-Swiper");
    if (portfolioEl) {
      new window.Swiper(portfolioEl, {
        slidesPerView: 2,
        spaceBetween: 14,
        mousewheel: { forceToAxis: true, sensitivity: 1 },
        pagination: {
          el: portfolioEl.querySelector(".swiper-pagination"),
          clickable: true,
          dynamicBullets: true,
        },
        breakpoints: {
          576: { slidesPerView: 2, spaceBetween: 20 },
          992: { slidesPerView: 3, spaceBetween: 28 },
        },
      });
    }
  }

  function initPortfolioFilters() {
    const filterContainer = document.getElementById("portfolio-filters");
    const grid = document.getElementById("masonry-portfolio-wrapper");
    if (!filterContainer || !grid) return;

    const buttons = Array.from(filterContainer.querySelectorAll(".filter-btn"));
    const cards = Array.from(grid.querySelectorAll("[data-category]"));
    const countEl = document.getElementById("portfolio-count");

    const applyFilter = (category) => {
      let visible = 0;
      cards.forEach((card) => {
        const match = category === "all" || card.dataset.category === category;
        card.hidden = !match;
        if (match) visible += 1;
      });
      buttons.forEach((btn) => {
        btn.setAttribute("aria-pressed", String(btn.dataset.filter === category));
      });
      if (countEl) {
        countEl.textContent = `${visible} project${visible === 1 ? "" : "s"}`;
      }
    };

    filterContainer.addEventListener("click", (e) => {
      const btn = e.target.closest(".filter-btn");
      if (!btn) return;
      const cat = btn.dataset.filter || "all";
      applyFilter(cat);
      const url = new URL(window.location.href);
      if (cat === "all") url.searchParams.delete("category");
      else url.searchParams.set("category", cat);
      window.history.replaceState({}, "", url);
    });

    const initialCat = new URLSearchParams(window.location.search).get("category") || "all";
    const valid = buttons.some((b) => b.dataset.filter === initialCat);
    applyFilter(valid ? initialCat : "all");
  }

  function initLiteEmbeds() {
    document.querySelectorAll(".lite-embed[data-embed-url]").forEach((box) => {
      const btn = box.querySelector(".lite-embed-play");
      if (!btn) return;
      btn.addEventListener("click", () => {
        const iframe = document.createElement("iframe");
        iframe.src = box.dataset.embedUrl;
        iframe.title = box.dataset.embedTitle || "Embedded Video Player";
        iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; fullscreen; web-share";
        iframe.referrerPolicy = "strict-origin-when-cross-origin";
        iframe.allowFullscreen = true;
        box.innerHTML = "";
        box.appendChild(iframe);
      });
    });
  }

  function initLightbox() {
    const triggers = document.querySelectorAll(".lightbox-trigger");
    if (!triggers.length) return;

    const dialog = document.createElement("dialog");
    dialog.className = "lightbox-dialog";
    dialog.setAttribute("aria-label", "Image preview");
    dialog.innerHTML = `
      <img class="lightbox-dialog-img" alt="">
      <div class="lightbox-dialog-bar">
        <span class="lightbox-caption"></span>
        <button type="button" class="lightbox-close" aria-label="Close image preview">Close</button>
      </div>
    `;
    document.body.appendChild(dialog);

    const imgEl = dialog.querySelector(".lightbox-dialog-img");
    const capEl = dialog.querySelector(".lightbox-caption");
    const closeBtn = dialog.querySelector(".lightbox-close");

    triggers.forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        imgEl.src = btn.dataset.src || "";
        imgEl.alt = btn.dataset.alt || "";
        capEl.textContent = btn.dataset.alt || "";
        dialog.showModal();
      });
    });

    closeBtn.addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (e) => {
      if (e.target === dialog) dialog.close();
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initNavigation();
    initTextFx();
    initScrollReveal();
    initSliders();
    initPortfolioFilters();
    initLiteEmbeds();
    initLightbox();
  });
})();

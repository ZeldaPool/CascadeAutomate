document.addEventListener("DOMContentLoaded", function () {
  setupSectionObserver();
});

let feedInitialized = false;

// Watches the feed section and starts initializing once we reach the section - Better load times
function setupSectionObserver() {
  const section = document.querySelector(".social-feed-section");
  if (!section) return;

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting && !feedInitialized) {
          feedInitialized = true;
          initSocialFeed();
        }
      });
    },
    {
      threshold: 0.1,
      rootMargin: "50px 0px",
    }
  );

  observer.observe(section);
}

// Lazy Loading for Images
function setupLazyLoading() {
  const lazyImages = document.querySelectorAll(".lazy-load");

  const imageObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const img = entry.target;
          const placeholder =
            img.parentNode.querySelector(".image-placeholder");

          img.src = img.dataset.src;
          img.removeAttribute("data-src");

          img.addEventListener("load", function () {
            this.classList.add("loaded");
            if (placeholder) placeholder.classList.add("hidden");
          });

          img.addEventListener("error", function () {
            const fallback = document.createElement("div");
            fallback.className = "image-fallback";
            fallback.innerHTML = `
                        <div class="fallback-content">
                            <i class="fab fa-facebook-f fa-lg mb-1"></i>
                            <p class="mb-0 small">Social Post</p>
                        </div>
                    `;
            this.parentNode.replaceChild(fallback, this);
          });

          imageObserver.unobserve(img);
        }
      });
    },
    {
      threshold: 0.1,
      rootMargin: "50px 0px",
    }
  );

  lazyImages.forEach((img) => imageObserver.observe(img));
}

// Setup All Buttons
function setupButtons() {
  // Header Social Media Button
  const socialMediaBtn = document.querySelector(".btn-social-media");
  if (socialMediaBtn) {
    socialMediaBtn.addEventListener("click", function (e) {
      showButtonLoading(this, "Loading...");
    });
  }

  // Bottom Facebook Button
  const facebookBtn = document.querySelector(".btn-facebook-bottom");
  if (facebookBtn) {
    facebookBtn.addEventListener("click", function (e) {
      showButtonLoading(this, "Opening Facebook...");
    });
  }
}

// Button Loading State - UX
function showButtonLoading(button, loadingText) {
  const originalText = button.innerHTML;
  button.innerHTML = `<i class="fas fa-spinner fa-spin me-2"></i>${loadingText}`;
  button.classList.add("disabled");

  setTimeout(() => {
    button.innerHTML = originalText;
    button.classList.remove("disabled");
  }, 1500);
}

// Setup Scroll Container
function setupScrollContainer() {
  const scrollContainer = document.querySelector(".posts-scroll-container");
  const scrollIndicator = document.querySelector(".scroll-indicator");

  if (!scrollContainer || !scrollIndicator) return;

  // Keyboard Navigation
  scrollContainer.setAttribute("tabindex", "0");
  scrollContainer.addEventListener("keydown", function (e) {
    const scrollAmount = 100;

    switch (e.key) {
      case "ArrowUp":
        e.preventDefault();
        this.scrollTop -= scrollAmount;
        break;
      case "ArrowDown":
        e.preventDefault();
        this.scrollTop += scrollAmount;
        break;
      case "PageUp":
        e.preventDefault();
        this.scrollTop -= this.clientHeight;
        break;
      case "PageDown":
        e.preventDefault();
        this.scrollTop += this.clientHeight;
        break;
    }
  });

  // Scroll Indicator Management - Bottom right corner - UX
  function updateScrollIndicator() {
    const isAtBottom =
      scrollContainer.scrollTop + scrollContainer.clientHeight >=
      scrollContainer.scrollHeight - 10;
    const isScrollable =
      scrollContainer.scrollHeight > scrollContainer.clientHeight;

    if (!isScrollable || isAtBottom) {
      scrollIndicator.classList.add("hidden");
    } else {
      scrollIndicator.classList.remove("hidden");
    }
  }

  scrollContainer.addEventListener("scroll", updateScrollIndicator);
  setTimeout(updateScrollIndicator, 100);
}

// Format Post Dates
function formatPostDates() {
  const dateElements = document.querySelectorAll(".post-date small");

  dateElements.forEach((dateEl) => {
    const dateText = dateEl.textContent.trim();
    const dateMatch = dateText.match(/\d{4}-\d{2}-\d{2}/);

    if (dateMatch) {
      const date = new Date(dateMatch[0]);
      const now = new Date();
      const diffTime = Math.abs(now - date);
      const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

      let formattedDate;
      if (diffDays === 1) {
        formattedDate = "Yesterday";
      } else if (diffDays < 7) {
        formattedDate = `${diffDays}d ago`;
      } else if (diffDays < 30) {
        const weeks = Math.floor(diffDays / 7);
        formattedDate = `${weeks}w ago`;
      } else {
        formattedDate = date.toLocaleDateString("en-US", {
          month: "short",
          day: "numeric",
        });
      }

      dateEl.innerHTML = `<i class="far fa-calendar-alt me-1"></i>${formattedDate}`;
    }
  });
}

// Post Click Tracking - Needs some updating
document.addEventListener("click", function (e) {
  if (e.target.classList.contains("read-more-btn")) {
    const postUrl = e.target.getAttribute("href");
    console.log("Post clicked:", postUrl);

    if (window.gtag) {
      window.gtag("event", "social_post_click", {
        event_category: "Social Media",
        event_label: postUrl,
      });
    }
  }
});

// Responsive Scroll Indicator - UX
window.addEventListener("resize", function () {
  clearTimeout(this.resizeTimeout);
  this.resizeTimeout = setTimeout(function () {
    const scrollContainer = document.querySelector(".posts-scroll-container");
    const scrollIndicator = document.querySelector(".scroll-indicator");

    if (scrollContainer && scrollIndicator) {
      const isScrollable =
        scrollContainer.scrollHeight > scrollContainer.clientHeight;
      const isAtBottom =
        scrollContainer.scrollTop + scrollContainer.clientHeight >=
        scrollContainer.scrollHeight - 10;

      if (!isScrollable || isAtBottom) {
        scrollIndicator.classList.add("hidden");
      } else {
        scrollIndicator.classList.remove("hidden");
      }
    }
  }, 250);
});

// Master function that fires all the opther functions
function initSocialFeed() {
  setupLazyLoading();
  setupButtons();
  formatPostDates();
  setupScrollContainer();
}

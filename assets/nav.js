(function () {
  function initQuestionNav() {
    const navBar = document.querySelector(".question-nav-bar");
    const links = Array.from(document.querySelectorAll(".question-link[data-target]"));
    if (!links.length) return false;

    let manualLockUntil = 0;

    const syncOffset = () => {
      if (!navBar) return;
      const topGap = window.innerWidth <= 640 ? 8 : 12;
      const offset = Math.ceil(navBar.getBoundingClientRect().height + topGap + 14);
      document.documentElement.style.setProperty("--nav-offset", `${offset}px`);
    };

    syncOffset();
    if (navBar && "ResizeObserver" in window) {
      new ResizeObserver(syncOffset).observe(navBar);
    }
    window.addEventListener("resize", syncOffset);

    const setActive = (targetId) => {
      links.forEach((link) => {
        const isMatch = link.dataset.target === targetId;
        link.classList.toggle("is-active", isMatch);
        if (isMatch) {
          link.setAttribute("aria-current", "true");
        } else {
          link.removeAttribute("aria-current");
        }
      });
    };

    links.forEach((link) => {
      if (link.dataset.boundNav) return;
      link.dataset.boundNav = "1";
      link.addEventListener("click", (event) => {
        const targetId = link.dataset.target;
        const target = document.getElementById(targetId);
        if (!target) return;
        event.preventDefault();
        syncOffset();
        manualLockUntil = Date.now() + 850;
        setActive(targetId);
        target.scrollIntoView({ behavior: "smooth", block: "start" });
        if (history.replaceState) {
          history.replaceState(null, "", "#" + targetId);
        }
      });
    });

    const cards = links
      .map((l) => document.getElementById(l.dataset.target))
      .filter(Boolean);

    const updateOnScroll = () => {
      if (Date.now() < manualLockUntil || !cards.length) return;
      if (window.scrollY < 160) {
        setActive(cards[0].id);
        return;
      }
      const atBottom =
        window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 24;
      if (atBottom) {
        setActive(cards[cards.length - 1].id);
        return;
      }
      const threshold = (navBar ? navBar.offsetHeight : 80) + 48;
      let current = cards[0];
      let currentTop = -Infinity;
      for (const card of cards) {
        const top = card.getBoundingClientRect().top;
        if (top <= threshold && top > currentTop + 8) {
          current = card;
          currentTop = top;
        }
      }
      setActive(current.id);
    };

    window.addEventListener("scroll", updateOnScroll, { passive: true });
    return true;
  }

  const timer = window.setInterval(() => {
    if (initQuestionNav()) {
      window.clearInterval(timer);
    }
  }, 150);
})();

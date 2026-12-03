(function () {
  function initQuestionNav() {
    const links = Array.from(document.querySelectorAll(".question-link[data-target]"));
    if (!links.length) return false;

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

    if ("IntersectionObserver" in window && cards.length) {
      const visible = new Map();
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              visible.set(entry.target.id, entry.intersectionRatio);
            } else {
              visible.delete(entry.target.id);
            }
          });
          if (visible.size > 0) {
            const topMost = cards.find((c) => visible.has(c.id));
            if (topMost) setActive(topMost.id);
          }
        },
        { rootMargin: "-110px 0px -45% 0px", threshold: [0.05, 0.25, 0.5] }
      );
      cards.forEach((card) => observer.observe(card));
    }

    return true;
  }

  const timer = window.setInterval(() => {
    if (initQuestionNav()) {
      window.clearInterval(timer);
    }
  }, 150);
})();

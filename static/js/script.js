(function () {
  "use strict";

  const menuButton = document.getElementById("mobileMenu");
  const navContent = document.getElementById("navContent");

  if (menuButton && navContent) {
    menuButton.addEventListener("click", () => {
      const opened = navContent.classList.toggle("is-open");
      menuButton.setAttribute("aria-expanded", String(opened));
      menuButton.innerHTML = opened ? '<i class="fa-solid fa-xmark"></i>' : '<i class="fa-solid fa-bars"></i>';
    });
    navContent.querySelectorAll("a").forEach(link => link.addEventListener("click", () => {
      navContent.classList.remove("is-open");
      menuButton.setAttribute("aria-expanded", "false");
      menuButton.innerHTML = '<i class="fa-solid fa-bars"></i>';
    }));
  }

  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.12 });
  document.querySelectorAll(".reveal").forEach(element => observer.observe(element));
})();

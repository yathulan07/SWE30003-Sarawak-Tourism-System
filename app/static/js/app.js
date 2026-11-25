/* Shared behaviour for every page. Keep it small and dependency-free.
   Pages must still work with JavaScript off (the nav stays open, the
   Explore menu is a <details> element). */
(function () {
  "use strict";

  // Mobile menu button -------------------------------------------------------
  var toggle = document.querySelector("[data-nav-toggle]");
  var panel = document.getElementById("site-nav");
  var sidenav = document.querySelector("[data-sidenav]");
  if (toggle && (panel || sidenav)) {
    toggle.addEventListener("click", function () {
      var open = !(toggle.getAttribute("aria-expanded") === "true");
      if (panel) panel.classList.toggle("is-open", open);
      if (sidenav) sidenav.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  // Explore menu: close on outside click or Escape ----------------------------
  var menus = document.querySelectorAll("[data-nav-menu]");
  document.addEventListener("click", function (event) {
    menus.forEach(function (menu) {
      if (!menu.contains(event.target)) menu.removeAttribute("open");
    });
  });
  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    menus.forEach(function (menu) {
      if (menu.hasAttribute("open")) {
        menu.removeAttribute("open");
        var summary = menu.querySelector("summary");
        if (summary) summary.focus();
      }
    });
  });

  // Dismiss buttons on alerts -------------------------------------------------
  document.addEventListener("click", function (event) {
    var button = event.target.closest("[data-dismiss]");
    if (button) button.closest(".alert").remove();
  });

  // Ask before a destructive action: <form data-confirm="Are you sure?"> -------
  document.addEventListener("submit", function (event) {
    var message = event.target.getAttribute && event.target.getAttribute("data-confirm");
    if (message && !window.confirm(message)) event.preventDefault();
  });

  // Small public API for module code -----------------------------------------
  // STO.setTripCount(n) updates the count beside "Trip plan" in the nav bar.
  window.STO = window.STO || {};
  window.STO.setTripCount = function (n) {
    document.querySelectorAll("[data-trip-count]").forEach(function (el) {
      el.firstChild.textContent = String(n);
      el.hidden = !n;
    });
  };
})();

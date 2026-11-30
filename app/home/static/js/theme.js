(function () {
  const storageKey = "moneywise-theme";
  const root = document.documentElement;

  function readTheme() {
    try {
      return localStorage.getItem(storageKey) === "light" ? "light" : "dark";
    } catch {
      return "dark";
    }
  }

  function saveTheme(theme) {
    try {
      localStorage.setItem(storageKey, theme);
    } catch {
      return;
    }
  }

  function updateButtons() {
    const isLight = root.dataset.theme === "light";
    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      const label = isLight ? "Modo escuro" : "Modo claro";
      const accessibleLabel = isLight
        ? "Tema claro ativado. Ativar modo escuro"
        : "Tema escuro ativado. Ativar modo claro";

      button.setAttribute("aria-label", accessibleLabel);
      button.setAttribute("aria-pressed", String(isLight));
      button.innerHTML = `<i class="bi ${isLight ? "bi-moon-stars" : "bi-sun"}" aria-hidden="true"></i><span>${label}</span>`;
    });
  }

  function updateThemeImages(theme) {
    document.querySelectorAll("[data-theme-image-dark][data-theme-image-light]").forEach((image) => {
      image.src = image.dataset[`themeImage${theme === "light" ? "Light" : "Dark"}`];
    });
  }

  function setTheme(theme) {
    root.dataset.theme = theme;
    saveTheme(theme);
    updateButtons();
    updateThemeImages(theme);
    window.dispatchEvent(new CustomEvent("moneywise-theme-change", {
      detail: { theme },
    }));
  }

  root.dataset.theme = readTheme();

  document.addEventListener("DOMContentLoaded", () => {
    if (!document.querySelector("[data-theme-toggle]")) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "theme-toggle theme-floating-toggle";
      button.setAttribute("data-theme-toggle", "");
      button.setAttribute("aria-label", "Alternar modo claro e escuro");
      document.body.appendChild(button);
    }

    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      button.addEventListener("click", () => {
        setTheme(root.dataset.theme === "light" ? "dark" : "light");
      });
    });
    updateButtons();
    updateThemeImages(root.dataset.theme);
  });
})();

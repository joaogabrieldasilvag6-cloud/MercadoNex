/**
 * Tema compartilhado do MercadoNex.
 * Todas as interfaces devem utilizar esta chave e a classe body.mn-dark.
 */
(function (window, document) {
  "use strict";
  const STORAGE_KEY = "mercadonex_configuracoes";
  const DEFAULTS = { tema: "claro" };

  function readSettings() {
    try {
      return { ...DEFAULTS, ...(JSON.parse(localStorage.getItem(STORAGE_KEY)) || {}) };
    } catch (error) {
      return { ...DEFAULTS };
    }
  }

  function apply(theme) {
    const normalized = theme === "escuro" ? "escuro" : "claro";
    document.body.classList.toggle("mn-dark", normalized === "escuro");
    document.documentElement.dataset.theme = normalized;
    const toggle = document.getElementById("themeToggle");
    if (toggle) {
      const dark = normalized === "escuro";
      toggle.innerHTML = dark ? '<i class="fa-solid fa-sun"></i>' : '<i class="fa-solid fa-moon"></i>';
      toggle.setAttribute("aria-label", dark ? "Ativar tema claro" : "Ativar tema escuro");
      toggle.setAttribute("title", dark ? "Ativar tema claro" : "Ativar tema escuro");
      toggle.setAttribute("aria-pressed", String(dark));
    }
    return normalized;
  }

  function setTheme(theme) {
    const settings = readSettings();
    settings.tema = theme === "escuro" ? "escuro" : "claro";
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(settings)); } catch (error) { /* armazenamento indisponível */ }
    return apply(settings.tema);
  }

  function toggleTheme() {
    return setTheme(document.body.classList.contains("mn-dark") ? "claro" : "escuro");
  }

  function init() {
    apply(readSettings().tema);
    const toggle = document.getElementById("themeToggle");
    if (toggle && !toggle.dataset.themeReady) {
      toggle.dataset.themeReady = "true";
      toggle.addEventListener("click", toggleTheme);
    }
  }

  window.MercadoNexTheme = { storageKey: STORAGE_KEY, get: () => readSettings().tema, set: setTheme, toggle: toggleTheme, apply: apply, init: init };
  // Aplicação antecipada para reduzir o flash do tema incorreto ao carregar.
  try { if (readSettings().tema === "escuro") document.documentElement.dataset.theme = "escuro"; } catch (error) { /* sem ação */ }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})(window, document);

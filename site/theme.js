// Runs before the page is painted (a plain script in <head>), so a dark page never flashes white on opening.
// The buttons in app.js save these two choices; with none saved the website opens light and in English.
(() => {
  const saved = (key) => { try { return localStorage.getItem(key); } catch { return null; } };
  document.documentElement.dataset.theme = saved("theme") === "dark" ? "dark" : "light";
  document.documentElement.lang = saved("lang") === "es" ? "es" : "en";
})();

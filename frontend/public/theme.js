// Runs before first paint (external file, because the CSP forbids inline scripts):
// pick the saved theme or the system one so there is no light flash in dark mode.
(function () {
  var saved = localStorage.getItem('sf_theme');
  var dark = saved ? saved === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
})();

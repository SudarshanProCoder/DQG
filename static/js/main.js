// Theme toggling with persistence
(function() {
  const root = document.documentElement;
  const key = 'dqg-theme';
  const toggle = document.getElementById('themeToggle');
  const saved = localStorage.getItem(key);
  if (saved) {
    root.setAttribute('data-theme', saved);
    const icon = toggle && toggle.querySelector('.theme-icon');
    if (icon) icon.textContent = saved === 'dark' ? '☀️' : '🌙';
  }
  if (toggle) {
    toggle.addEventListener('click', function() {
      const current = root.getAttribute('data-theme') || 'light';
      const next = current === 'light' ? 'dark' : 'light';
      root.setAttribute('data-theme', next);
      localStorage.setItem(key, next);
      const icon = toggle.querySelector('.theme-icon');
      if (icon) icon.textContent = next === 'dark' ? '☀️' : '🌙';
    });
  }
})();

// Sidebar toggle removed per spec (navbar stays steady)



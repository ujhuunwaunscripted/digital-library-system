document.addEventListener('DOMContentLoaded', () => {
  const sidebar = document.querySelector('[data-sidebar]');
  const toggle = document.querySelector('[data-sidebar-toggle]');
  if (!sidebar || !toggle) return;
  toggle.addEventListener('click', () => {
    const expanded = sidebar.classList.toggle('is-expanded');
    toggle.setAttribute('aria-expanded', String(expanded));
  });
});

/*!
 * MOS Custom WebUI CSS - runtime loader
 *
 * Injected into /var/www/index.html by the custom-css plugin.
 * Loads:
 *   style.css        always            (global overrides)
 *   style-dark.css   when the MOS UI runs the dark theme
 *   style-light.css  otherwise
 *
 * The three files are rendered from settings.json on every save and on every
 * boot, so this loader never needs to fetch the settings itself.
 *
 * Theme detection: MOS is a Vuetify 3 SPA. Vuetify puts the theme class on its
 * app root (.v-application), NOT on <html>, so watching <html> alone finds
 * nothing and the dark sheet never loads (0.1.0 bug). Vuetify also mounts after
 * DOMContentLoaded, hence the short re-check loop below.
 */
(function () {
  'use strict';

  var BASE = '/_plugins/custom-css/';
  var STAMP = '?v=' + Date.now();

  function classTheme(el) {
    if (!el || !el.classList) return null;
    if (el.classList.contains('v-theme--dark') || el.classList.contains('dark')) return 'dark';
    if (el.classList.contains('v-theme--light') || el.classList.contains('light')) return 'light';
    return null;
  }

  function themeName() {
    var found =
      classTheme(document.querySelector('.v-application')) ||
      classTheme(document.querySelector('#app')) ||
      classTheme(document.documentElement) ||
      classTheme(document.body);
    if (found) return found;
    // Fall back to the preference MOS stores, then to the OS setting.
    try {
      var pref = localStorage.getItem('userThemePreference');
      if (pref === 'dark' || pref === 'light') return pref;
      if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) return 'dark';
    } catch (e) {
      /* private mode / storage disabled - default to light */
    }
    return 'light';
  }

  function ensureLink(id, href) {
    var el = document.getElementById(id);
    if (!el) {
      el = document.createElement('link');
      el.id = id;
      el.rel = 'stylesheet';
      el.type = 'text/css';
      document.head.appendChild(el);
    }
    if (el.getAttribute('href') !== href) {
      el.setAttribute('href', href);
    }
    return el;
  }

  function apply() {
    ensureLink('mos-custom-css', BASE + 'style.css' + STAMP);
    ensureLink(
      'mos-custom-css-theme',
      BASE + (themeName() === 'dark' ? 'style-dark.css' : 'style-light.css') + STAMP
    );
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', apply, { once: true });
  } else {
    apply();
  }

  // Debounced: Vuetify touches class attributes constantly, but ensureLink only
  // rewrites href when the chosen sheet actually changed.
  var pending = false;
  function schedule() {
    if (pending) return;
    pending = true;
    setTimeout(function () {
      pending = false;
      apply();
    }, 60);
  }

  try {
    new MutationObserver(schedule).observe(document.documentElement, {
      subtree: true,
      attributes: true,
      attributeFilter: ['class', 'data-theme'],
    });
  } catch (e) {
    /* MutationObserver always exists in supported browsers - ignore */
  }

  // Vuetify mounts (and re-themes) well after DOMContentLoaded: re-check briefly.
  var ticks = 0;
  var timer = setInterval(function () {
    apply();
    if (++ticks > 12) clearInterval(timer);
  }, 250);
})();

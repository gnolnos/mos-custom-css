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
 */
(function () {
  'use strict';

  var BASE = '/_plugins/custom-css/';
  var STAMP = '?v=' + Date.now();

  function themeIsDark() {
    var root = document.documentElement;
    return root.classList.contains('v-theme--dark') || root.classList.contains('dark');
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
      BASE + (themeIsDark() ? 'style-dark.css' : 'style-light.css') + STAMP
    );
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', apply, { once: true });
  } else {
    apply();
  }

  // Theme switches are class changes on <html>, so watch that attribute only.
  try {
    new MutationObserver(apply).observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['class', 'data-theme'],
    });
  } catch (e) {
    /* MutationObserver always exists in supported browsers - ignore */
  }
})();

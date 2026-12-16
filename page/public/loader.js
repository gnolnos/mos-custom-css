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
 * Enabled flag (0.1.2): apply writes state.js next to the sheets. The loader
 * asks for it BEFORE injecting anything, so a node whose plugin is switched off
 * stays stock even while a browser still holds a cached index.html with this
 * <script> in it. `apply` also strips the tag when disabling, so normally this
 * check never even runs - it is the belt to that braces. A failed fetch (tag
 * left behind by an old version, plugin dir removed) is treated as "enabled" so
 * an unreachable state file can never silently disable a working theme.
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
  var LINKS = ['mos-custom-css', 'mos-custom-css-theme'];

  var enabled = true; // optimistic: verified against state.js below
  var observer = null;
  var poll = null;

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
    if (!enabled) return;
    ensureLink('mos-custom-css', BASE + 'style.css' + STAMP);
    ensureLink(
      'mos-custom-css-theme',
      BASE + (themeName() === 'dark' ? 'style-dark.css' : 'style-light.css') + STAMP
    );
  }

  // Plugin switched off: drop what we injected and stop watching the DOM, so a
  // tab that was open across the switch goes back to stock on reload.
  function teardown() {
    enabled = false;
    LINKS.forEach(function (id) {
      var el = document.getElementById(id);
      if (el && el.parentNode) el.parentNode.removeChild(el);
    });
    if (observer) {
      try {
        observer.disconnect();
      } catch (e) {
        /* already gone */
      }
      observer = null;
    }
    if (poll) {
      clearInterval(poll);
      poll = null;
    }
  }

  function schedule() {
    if (pending) return;
    pending = true;
    setTimeout(function () {
      pending = false;
      apply();
    }, 60);
  }
  var pending = false;

  function start() {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', apply, { once: true });
    } else {
      apply();
    }

    // Debounced: Vuetify touches class attributes constantly, but ensureLink only
    // rewrites href when the chosen sheet actually changed.
    try {
      observer = new MutationObserver(schedule);
      observer.observe(document.documentElement, {
        subtree: true,
        attributes: true,
        attributeFilter: ['class', 'data-theme'],
      });
    } catch (e) {
      /* MutationObserver always exists in supported browsers - ignore */
    }

    // Vuetify mounts (and re-themes) well after DOMContentLoaded: re-check briefly.
    var ticks = 0;
    poll = setInterval(function () {
      apply();
      if (++ticks > 12) {
        clearInterval(poll);
        poll = null;
      }
    }, 250);
  }

  function readState() {
    if (typeof fetch !== 'function') return Promise.resolve(true);
    return fetch(BASE + 'state.js?' + Date.now(), { cache: 'no-store' })
      .then(function (res) {
        if (!res.ok) return true; // no state file -> assume enabled
        return res.text();
      })
      .then(function (text) {
        var m = /"enabled"\s*:\s*(true|false)/.exec(text || '');
        return m ? m[1] === 'true' : true;
      })
      .catch(function () {
        return true;
      });
  }

  // Nothing is injected until the flag is known: a disabled node must never
  // flash its old theme before reverting.
  readState().then(function (on) {
    enabled = on;
    if (enabled) start();
    else teardown();
  });
})();

import { createApp } from 'vue';
import Plugin from './Plugin.vue';

// Dev-only harness: `npm run dev` renders the page with Vuetify installed
// locally and the MOS API mocked, so the component can be exercised without a
// node. None of this ends up in the federated bundle (only ./Plugin is exposed).
const MOCK_SETTINGS = {
  enabled: true,
  css: '/* Global CSS */\n:root {\n  --v-theme-primary: 31, 133, 86;\n}\n\npre, code { white-space: pre-wrap; }',
  css_dark: 'html.v-theme--dark {\n  --v-theme-background: 16, 18, 20;\n}',
  css_light: 'html.v-theme--light {\n  --v-theme-background: 250, 250, 250;\n}',
};

const MOCK_STATUS = {
  success: true,
  enabled: true,
  css_bytes: MOCK_SETTINGS.css.length,
  css_dark_bytes: MOCK_SETTINGS.css_dark.length,
  css_light_bytes: MOCK_SETTINGS.css_light.length,
  rendered: { 'style.css': 420, 'style-dark.css': 120, 'style-light.css': 96 },
  web_root: '/var/www/mos-plugins/custom-css',
  web_root_ready: true,
  assets_dir: '/boot/config/plugins/custom-css/assets',
  assets_url: '/_plugins/custom-css/assets/',
  assets: [
    { name: 'bg.jpg', size: 482133 },
    { name: 'fonts/mono.woff2', size: 20480 },
  ],
  assets_count: 2,
  index: '/var/www/index.html',
  injected: true,
  settings_path: '/boot/optional/plugins/custom-css/settings.json',
  applied_at: '2026-12-14 19:37:46',
  plugin: 'custom-css',
};

const jsonResponse = (data) =>
  new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } });

const installFetchMock = () => {
  window.fetch = async (url, opts = {}) => {
    const target = String(url);
    if (target.includes('/plugins/settings/custom-css')) {
      if ((opts.method || 'GET').toUpperCase() === 'POST') return jsonResponse({ success: true });
      return jsonResponse(MOCK_SETTINGS);
    }
    if (target.includes('/plugins/query')) return jsonResponse({ success: true, output: MOCK_STATUS });
    return jsonResponse({});
  };
};

async function boot() {
  const app = createApp(Plugin);

  if (import.meta.env.DEV) {
    installFetchMock();
    const [vuetifyMod, componentsMod, directivesMod] = await Promise.all([
      import('vuetify'),
      import('vuetify/components'),
      import('vuetify/directives'),
      import('vuetify/styles'),
    ]);
    app.use(
      vuetifyMod.createVuetify({
        components: componentsMod,
        directives: directivesMod,
        theme: { defaultTheme: 'dark' },
      })
    );
  }

  app.mount('#app');
}

boot();

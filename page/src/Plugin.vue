<template>
  <div class="cc-root">
    <v-card class="mb-4">
      <v-card-title class="d-flex align-center flex-wrap" style="gap: 8px">
        <v-icon class="mr-1">mdi-palette-outline</v-icon>
        <span>Custom WebUI CSS</span>
        <v-chip
          size="small"
          variant="flat"
          :color="form.enabled ? 'success' : 'grey-darken-2'"
        >
          {{ form.enabled ? "Enabled" : "Disabled" }}
        </v-chip>
        <v-spacer />
        <v-switch
          v-model="form.enabled"
          color="primary"
          density="compact"
          hide-details
          inset
          :label="form.enabled ? 'On' : 'Off'"
        />
      </v-card-title>
      <v-card-text class="pt-0 text-body-2 text-medium-emphasis">
        Injects your CSS into every MOS WebUI page. The CSS is stored on the flash
        drive in <code>/boot/config/plugins/custom-css/</code> and re-rendered to the
        web root on every save and every boot.
        <div class="mt-2">
          Need a starting point? Eight glass palettes (blue, green, red, purple,
          orange, space, pink, yellow — a dark and a light sheet for each) live in the
          repo under <code>examples/themes/</code>, generated for MOS (the
          glass-over-wallpaper idea credited to
          <a href="https://github.com/Wh1t3Rose/Unraid-Themes" target="_blank" rel="noopener">Wh1t3Rose/Unraid-Themes</a>):
          <a href="https://github.com/gnolnos/mos-custom-css/tree/main/examples/themes" target="_blank" rel="noopener">browse the samples</a>.
        </div>
      </v-card-text>
      <v-card-text v-if="error" class="pt-0">
        <v-alert type="error" variant="tonal" density="compact">{{ error }}</v-alert>
      </v-card-text>
      <v-card-text v-else-if="status && !status.injected" class="pt-0">
        <v-alert type="warning" variant="tonal" density="compact">
          The loader script is not present in index.html — press "Save &amp; Apply" to repair it.
        </v-alert>
      </v-card-text>
    </v-card>

    <v-card class="mb-4">
      <v-card-title class="d-flex align-center flex-wrap" style="gap: 6px">
        <v-btn
          v-for="t in tabs"
          :key="t.key"
          size="small"
          :variant="tab === t.key ? 'flat' : 'text'"
          :color="tab === t.key ? 'primary' : undefined"
          @click="tab = t.key"
        >
          {{ t.label }}
        </v-btn>
        <v-spacer />
        <span class="text-caption text-medium-emphasis">{{ counter }}</span>
      </v-card-title>

      <v-card-text class="pt-0">
        <div v-if="loading" class="d-flex justify-center py-10">
          <v-progress-circular indeterminate color="primary" />
        </div>

        <template v-else-if="tab !== 'assets'">
          <textarea
            v-model="form[tabField]"
            class="cc-editor"
            spellcheck="false"
            autocapitalize="off"
            autocomplete="off"
            wrap="off"
            :placeholder="placeholder"
          ></textarea>
          <div class="text-caption text-medium-emphasis mt-2">{{ hint }}</div>
        </template>

        <template v-else>
          <div class="text-body-2 mb-2">
            Put files (background images, fonts, …) on the flash drive in:
          </div>
          <code class="cc-path">/boot/config/plugins/custom-css/assets/</code>
          <div class="text-body-2 mt-3">
            Then press <strong>Sync assets</strong>. They are served at
            <code class="cc-path">/_plugins/custom-css/assets/&lt;file&gt;</code>, so use them in CSS like:
          </div>
          <pre class="cc-pre">body { background-image: url('/_plugins/custom-css/assets/bg.jpg'); }</pre>
          <div class="d-flex align-center mt-3" style="gap: 10px">
            <v-btn size="small" variant="tonal" color="primary" :loading="syncing" @click="syncAssets">
              Sync assets
            </v-btn>
            <v-btn size="small" variant="text" @click="refreshStatus">Refresh list</v-btn>
            <span class="text-caption text-medium-emphasis">
              {{ status ? status.assets_count : 0 }} file(s) on flash
            </span>
          </div>
          <ul v-if="status && status.assets.length" class="cc-assets">
            <li v-for="a in status.assets" :key="a.name">
              <span class="cc-asset-name">{{ a.name }}</span>
              <span class="text-caption text-medium-emphasis">{{ humanSize(a.size) }}</span>
            </li>
          </ul>
          <div v-else class="text-caption text-medium-emphasis mt-3">No assets yet.</div>
        </template>
      </v-card-text>

      <v-card-actions v-if="!loading && tab !== 'assets'" class="px-4 pb-3" style="gap: 8px">
        <v-btn color="primary" :loading="saving" @click="save">Save &amp; Apply</v-btn>
        <v-btn variant="text" :disabled="saving" @click="load">Reload</v-btn>
        <v-btn variant="text" :color="preview ? 'warning' : undefined" @click="togglePreview">
          {{ preview ? "Stop preview" : "Preview" }}
        </v-btn>
        <v-spacer />
        <v-btn variant="text" prepend-icon="mdi-plus" @click="insertSample">Insert sample</v-btn>
      </v-card-actions>
    </v-card>

    <v-card class="mb-6">
      <v-card-title>Status</v-card-title>
      <v-card-text>
        <div class="cc-grid">
          <span class="text-medium-emphasis">Loader injected</span>
          <span>{{ status ? (status.injected ? "yes" : "no") : "—" }}</span>
          <span class="text-medium-emphasis">Web root ready</span>
          <span>{{ status ? (status.web_root_ready ? "yes" : "no") : "—" }}</span>
          <span class="text-medium-emphasis">Last applied</span>
          <span>{{ status ? status.applied_at : "—" }}</span>
          <span class="text-medium-emphasis">Rendered sizes</span>
          <span v-if="status">
            global {{ humanSize(status.rendered["style.css"]) }} ·
            dark {{ humanSize(status.rendered["style-dark.css"]) }} ·
            light {{ humanSize(status.rendered["style-light.css"]) }}
          </span>
          <span v-else>—</span>
          <span class="text-medium-emphasis">Settings file</span>
          <span><code class="cc-path">{{ status ? status.settings_path : "—" }}</code></span>
        </div>
      </v-card-text>
    </v-card>

    <v-snackbar v-model="snack" :timeout="4000" location="bottom">
      {{ message }}
    </v-snackbar>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, watch } from "vue";

const PLUGIN = "custom-css";
const PREVIEW_ID = "mos-custom-css-live-preview";

const SAMPLE = {
  css: `/* Global CSS — applies to every page, light and dark */
:root {
  /* Vuetify theme colours are RGB triplets, no rgb() wrapper */
  /* --v-theme-primary: 31, 133, 86; */
}

/* Example: never let a long log line break the layout */
pre, code, .text-mono {
  white-space: pre-wrap;
  word-break: break-word;
}
`,
  dark: `/* Dark theme only (html.v-theme--dark) */
html.v-theme--dark {
  /* --v-theme-background: 16, 18, 20; */
  /* --v-theme-surface: 24, 27, 31; */
}
`,
  light: `/* Light theme only (html.v-theme--light) */
`,
};

const tabs = [
  { key: "css", label: "Global CSS" },
  { key: "dark", label: "Dark theme" },
  { key: "light", label: "Light theme" },
  { key: "assets", label: "Assets" },
];

const form = reactive({ enabled: true, css: "", css_dark: "", css_light: "" });
const tab = ref("css");
const loading = ref(true);
const saving = ref(false);
const syncing = ref(false);
const preview = ref(false);
const error = ref("");
const message = ref("");
const snack = ref(false);
const status = ref(null);

const tabField = computed(() => (tab.value === "dark" ? "css_dark" : tab.value === "light" ? "css_light" : "css"));

const counter = computed(() => {
  if (tab.value === "assets") {
    return status.value ? `${status.value.assets_count} asset file(s)` : "";
  }
  return `${(form[tabField.value] || "").length} characters`;
});

const hint = computed(() => {
  if (tab.value === "dark") return "Loaded only while the MOS UI runs the dark theme.";
  if (tab.value === "light") return "Loaded only while the MOS UI runs the light theme.";
  return "Loaded on every page, before the theme-specific sheet.";
});

const themeMode = () => {
  // MOS is a Vuetify 3 SPA: the theme class sits on the app root (.v-application),
  // not on <html>. Same order of detection as loader.js.
  const nodes = [".v-application", "#app", "html", "body"];
  for (const sel of nodes) {
    const el = sel === "html" ? document.documentElement : sel === "body" ? document.body : document.querySelector(sel);
    if (!el || !el.classList) continue;
    if (el.classList.contains("v-theme--dark") || el.classList.contains("dark")) return "dark";
    if (el.classList.contains("v-theme--light") || el.classList.contains("light")) return "light";
  }
  try {
    const pref = localStorage.getItem("userThemePreference");
    if (pref === "dark" || pref === "light") return pref;
    if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) return "dark";
  } catch (e) {
    /* storage blocked */
  }
  return "light";
};

const placeholder = computed(() => {
  if (tab.value === "dark") return SAMPLE.dark;
  if (tab.value === "light") return SAMPLE.light;
  return SAMPLE.css;
});

const authHeaders = () => ({ Authorization: "Bearer " + (localStorage.getItem("authToken") || "") });

const notify = (text) => {
  message.value = text;
  snack.value = true;
};

const humanSize = (bytes) => {
  const n = Number(bytes) || 0;
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
};

const query = async (action) => {
  const res = await fetch("/api/v1/mos/plugins/query", {
    method: "POST",
    headers: { ...authHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify({ command: "custom-css-query", args: [action], parse_json: true, timeout: 30 }),
  });
  const data = await res.json();
  if (!data.success) {
    throw new Error(typeof data.output === "string" ? data.output : "custom-css-query failed");
  }
  return data.output;
};

const refreshStatus = async () => {
  try {
    const out = await query("status");
    if (out && typeof out === "object") status.value = out;
  } catch (e) {
    error.value = `Backend unavailable: ${e.message}`;
  }
};

const load = async () => {
  loading.value = true;
  error.value = "";
  try {
    const res = await fetch(`/api/v1/mos/plugins/settings/${PLUGIN}`, { headers: authHeaders() });
    if (res.ok) {
      const data = await res.json();
      form.enabled = data.enabled !== false;
      form.css = typeof data.css === "string" ? data.css : SAMPLE.css;
      form.css_dark = typeof data.css_dark === "string" ? data.css_dark : SAMPLE.dark;
      form.css_light = typeof data.css_light === "string" ? data.css_light : SAMPLE.light;
    } else if (res.status === 401) {
      error.value = "Not authorised — sign in to the MOS UI again.";
    } else if (res.status !== 404) {
      error.value = `Reading settings failed: HTTP ${res.status}`;
    }
    await refreshStatus();
  } catch (e) {
    error.value = e.message;
  } finally {
    loading.value = false;
  }
};

const save = async () => {
  saving.value = true;
  error.value = "";
  try {
    const res = await fetch(`/api/v1/mos/plugins/settings/${PLUGIN}`, {
      method: "POST",
      headers: { ...authHeaders(), "Content-Type": "application/json" },
      body: JSON.stringify({
        enabled: !!form.enabled,
        css: form.css || "",
        css_dark: form.css_dark || "",
        css_light: form.css_light || "",
      }),
    });
    if (!res.ok) throw new Error(`Saving settings failed: HTTP ${res.status}`);

    const out = await query("apply");
    if (out && typeof out === "object") status.value = out;
    if (out && out.injected === false) {
      error.value = "Settings saved, but index.html was not patched. Check the MOS logs for the custom-css plugin.";
    }

    preview.value = false;
    renderPreview();
    bustServedCss();
    notify("Saved and applied.");
  } catch (e) {
    error.value = e.message;
  } finally {
    saving.value = false;
  }
};

const syncAssets = async () => {
  syncing.value = true;
  error.value = "";
  try {
    const out = await query("sync-assets");
    await refreshStatus();
    notify(`Assets synced (${out && out.assets_count != null ? out.assets_count : 0} file(s)).`);
  } catch (e) {
    error.value = e.message;
  } finally {
    syncing.value = false;
  }
};

const insertSample = () => {
  if (tab.value === "assets") return;
  const key = tabField.value;
  const sample = tab.value === "dark" ? SAMPLE.dark : tab.value === "light" ? SAMPLE.light : SAMPLE.css;
  form[key] = (form[key] ? form[key].replace(/\s*$/, "\n\n") : "") + sample;
};

const bustServedCss = () => {
  ["mos-custom-css", "mos-custom-css-theme"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    const href = (el.getAttribute("href") || "").split("?")[0];
    if (href) el.setAttribute("href", `${href}?v=${Date.now()}`);
  });
};

const renderPreview = () => {
  let el = document.getElementById(PREVIEW_ID);
  if (!preview.value) {
    if (el) el.textContent = "";
    return;
  }
  if (!el) {
    el = document.createElement("style");
    el.id = PREVIEW_ID;
    document.head.appendChild(el);
  }
  const isDark = themeMode() === "dark";
  const themeCss = isDark ? form.css_dark : form.css_light;
  el.textContent = `${form.css || ""}\n${themeCss || ""}`;
};

const togglePreview = () => {
  preview.value = !preview.value;
  renderPreview();
};

watch(() => [form.css, form.css_dark, form.css_light], renderPreview);

const PAGE_CSS_ID = "mos-custom-css-page-style";
const PAGE_CSS = `
.cc-editor {
  width: 100%;
  min-height: 340px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
  font-size: 13px;
  line-height: 1.55;
  padding: 12px 14px;
  border-radius: 10px;
  border: 1px solid rgba(var(--v-border-color, 128, 128, 128), var(--v-border-opacity, 0.24));
  background: rgba(var(--v-theme-surface-variant, 128, 128, 128), 0.25);
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  resize: vertical;
  tab-size: 2;
}
.cc-editor:focus {
  outline: 2px solid rgb(var(--v-theme-primary, 31, 133, 86));
  outline-offset: 1px;
}
.cc-path {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px;
  padding: 2px 6px;
  border-radius: 6px;
  background: rgba(var(--v-theme-surface-variant, 128, 128, 128), 0.35);
}
.cc-pre {
  margin-top: 8px;
  padding: 10px 12px;
  border-radius: 8px;
  font-size: 12px;
  overflow-x: auto;
  background: rgba(var(--v-theme-surface-variant, 128, 128, 128), 0.3);
}
.cc-assets {
  list-style: none;
  padding: 0;
  margin: 14px 0 0;
  max-height: 260px;
  overflow-y: auto;
}
.cc-assets li {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 6px 2px;
  border-bottom: 1px solid rgba(var(--v-border-color, 128, 128, 128), 0.16);
}
.cc-asset-name {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px;
  word-break: break-all;
}
.cc-grid {
  display: grid;
  grid-template-columns: minmax(160px, max-content) 1fr;
  gap: 8px 20px;
  font-size: 13px;
}
`;

// The host app does not import a plugin's extracted CSS bundle, so the page
// carries its own stylesheet and drops it into <head> when it is mounted.
const ensurePageCss = () => {
  if (document.getElementById(PAGE_CSS_ID)) return;
  const el = document.createElement("style");
  el.id = PAGE_CSS_ID;
  el.textContent = PAGE_CSS;
  document.head.appendChild(el);
};

onMounted(() => {
  ensurePageCss();
  load();
});

onUnmounted(() => {
  const previewEl = document.getElementById(PREVIEW_ID);
  if (previewEl) previewEl.remove();
  const cssEl = document.getElementById(PAGE_CSS_ID);
  if (cssEl) cssEl.remove();
});
</script>

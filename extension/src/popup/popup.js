import { CATEGORIES } from "../classification/taxonomy.js";
import { getSettings, saveSettings } from "../classification/settings.js";

let settings;

function showStatus(text) {
  const status = document.getElementById("status");
  status.textContent = text;
  setTimeout(() => {
    if (status.textContent === text) status.textContent = "";
  }, 1500);
}

async function persist() {
  await saveSettings(settings);
  showStatus("Saved");
}

function renderCategories() {
  const container = document.getElementById("categories");
  container.textContent = "";

  for (const [key, meta] of Object.entries(CATEGORIES)) {
    const label = document.createElement("label");
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = settings.allowedCategories.includes(key);
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) {
        if (!settings.allowedCategories.includes(key)) settings.allowedCategories.push(key);
      } else {
        settings.allowedCategories = settings.allowedCategories.filter((c) => c !== key);
      }
      persist();
    });

    const text = document.createElement("span");
    text.textContent = meta.label;
    text.title = meta.description;

    label.appendChild(checkbox);
    label.appendChild(text);
    container.appendChild(label);
  }
}

function bindCheckbox(id, key) {
  const el = document.getElementById(id);
  el.checked = settings[key];
  el.addEventListener("change", () => {
    settings[key] = el.checked;
    persist();
  });
}

function bindTextInput(id, getter, setter) {
  const el = document.getElementById(id);
  el.value = getter();
  el.addEventListener("change", () => {
    setter(el.value.trim());
    persist();
  });
}

function updateByokVisibility() {
  document.getElementById("byok-fields").style.display =
    settings.provider === "byok" ? "" : "none";
}

async function init() {
  settings = await getSettings();

  renderCategories();
  bindCheckbox("paused", "paused");
  bindCheckbox("use-shared-lookup", "useSharedLookup");
  bindCheckbox("contribute-labels", "contributeLabels");

  for (const radio of document.querySelectorAll('input[name="provider"]')) {
    radio.checked = radio.value === settings.provider;
    radio.addEventListener("change", () => {
      settings.provider = radio.value;
      updateByokVisibility();
      persist();
    });
  }
  updateByokVisibility();

  bindTextInput("byok-base-url", () => settings.byok.baseUrl, (v) => (settings.byok.baseUrl = v));
  bindTextInput("byok-api-key", () => settings.byok.apiKey, (v) => (settings.byok.apiKey = v));
  bindTextInput("byok-model", () => settings.byok.model, (v) => (settings.byok.model = v));
  bindTextInput("service-url", () => settings.serviceUrl, (v) => (settings.serviceUrl = v));
}

init();
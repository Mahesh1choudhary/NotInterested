import { ALL_CATEGORY_KEYS } from "./taxonomy.js";

export const DEFAULT_SETTINGS = {
  paused: false,
  // Categories the user wants to SEE. Default: everything (filter inactive).
  allowedCategories: [...ALL_CATEGORY_KEYS],
  // "byok" = user's own OpenAI-compatible API key; "service" = the NotInterested backend
  provider: "byok",
  byok: {
    baseUrl: "https://api.openai.com/v1",
    apiKey: "",
    model: "gpt-4o-mini",
  },
  serviceUrl: "http://localhost:8009",
  // Check the shared cache before spending an LLM call (labels-only lookup).
  useSharedLookup: false,
  // Contribute labels produced by the user's own LLM back to the service.
  contributeLabels: false,
};

export async function getSettings() {
  const stored = await chrome.storage.local.get("settings");
  const settings = stored.settings || {};
  return {
    ...DEFAULT_SETTINGS,
    ...settings,
    byok: { ...DEFAULT_SETTINGS.byok, ...(settings.byok || {}) },
  };
}

export async function saveSettings(settings) {
  await chrome.storage.local.set({ settings });
}
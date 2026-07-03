// Local per-URN label cache in chrome.storage.local. A post is classified
// once and remembered across sessions; entries under an old taxonomy
// version are treated as misses.
import { TAXONOMY_VERSION } from "../classification/taxonomy.js";

const KEY_PREFIX = "label:";

export async function getCachedLabels(urns) {
  const keys = urns.map((urn) => KEY_PREFIX + urn);
  const stored = await chrome.storage.local.get(keys);

  const labels = {};
  for (const urn of urns) {
    const entry = stored[KEY_PREFIX + urn];
    if (entry && entry.taxonomyVersion === TAXONOMY_VERSION) {
      labels[urn] = entry;
    }
  }
  return labels;
}

export async function cacheLabels(labelsByUrn) {
  const toStore = {};
  for (const [urn, label] of Object.entries(labelsByUrn)) {
    toStore[KEY_PREFIX + urn] = label;
  }
  if (Object.keys(toStore).length > 0) {
    await chrome.storage.local.set(toStore);
  }
}
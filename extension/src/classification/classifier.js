// Orchestrates the classification pipeline for a batch of posts:
//   local cache -> (optional) shared-service lookup -> chosen provider -> cache
// Runs in the background service worker (network calls need host permissions,
// not the page's CORS context).
import { cacheLabels, getCachedLabels } from "../cache/label_cache.js";
import { classifyWithByok } from "./provider_byok.js";
import { classifyViaService, contributeToService, lookupViaService } from "./provider_service.js";
import { getSettings } from "./settings.js";

const MAX_POSTS_PER_LLM_CALL = 20;

export async function classifyPosts(posts) {
  const settings = await getSettings();
  const labelsByUrn = {};

  // 1. Local cache
  const urns = posts.map((post) => post.urn);
  Object.assign(labelsByUrn, await getCachedLabels(urns));
  let misses = posts.filter((post) => !labelsByUrn[post.urn]);
  if (misses.length === 0) return labelsByUrn;

  // 2. Shared cache lookup (URNs only). For the "service" provider this is
  // redundant — /classify is already cache-first server-side.
  if (settings.useSharedLookup && settings.provider !== "service") {
    try {
      const sharedLabels = await lookupViaService(misses.map((p) => p.urn), settings.serviceUrl);
      Object.assign(labelsByUrn, sharedLabels);
      await cacheLabels(sharedLabels);
      misses = misses.filter((post) => !labelsByUrn[post.urn]);
    } catch (e) {
      console.warn("[NotInterested] shared lookup failed:", e);
    }
  }
  if (misses.length === 0) return labelsByUrn;

  // 3. Classify remaining posts with the chosen provider, in batches.
  const freshLabels = {};
  for (let i = 0; i < misses.length; i += MAX_POSTS_PER_LLM_CALL) {
    const batch = misses.slice(i, i + MAX_POSTS_PER_LLM_CALL);
    try {
      let batchLabels;
      if (settings.provider === "service") {
        batchLabels = await classifyViaService(batch, settings.serviceUrl);
      } else {
        if (!settings.byok.apiKey) {
          console.warn("[NotInterested] no API key configured; skipping classification");
          break;
        }
        batchLabels = await classifyWithByok(batch, settings.byok);
      }
      Object.assign(freshLabels, batchLabels);
    } catch (e) {
      console.warn("[NotInterested] classification batch failed:", e);
    }
  }

  Object.assign(labelsByUrn, freshLabels);
  await cacheLabels(freshLabels);

  // 4. Optionally contribute labels the user's own LLM produced (fire-and-forget).
  if (settings.contributeLabels && settings.provider === "byok" && Object.keys(freshLabels).length > 0) {
    contributeToService(freshLabels, settings.serviceUrl).catch((e) =>
      console.warn("[NotInterested] contribution failed:", e)
    );
  }

  return labelsByUrn;
}
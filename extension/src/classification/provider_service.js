// Talks to the NotInterested backend (service/app_src/api/classification_routes.py).
import { TAXONOMY_VERSION } from "./taxonomy.js";

function baseUrl(serviceUrl) {
  return serviceUrl.replace(/\/$/, "");
}

function toLabel(result) {
  return {
    category: result.category,
    confidence: result.confidence,
    modelName: result.model_name,
    taxonomyVersion: TAXONOMY_VERSION,
  };
}

// POST /v1/classifications/classify — sends post text, gets labels.
export async function classifyViaService(posts, serviceUrl) {
  const response = await fetch(`${baseUrl(serviceUrl)}/v1/classifications/classify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      posts: posts.map((post) => ({
        urn: post.urn,
        text: post.text,
        author_type: post.authorType || "unknown",
      })),
    }),
  });
  if (!response.ok) {
    throw new Error(`Service /classify returned ${response.status}`);
  }
  const data = await response.json();

  const labelsByUrn = {};
  for (const result of data.results || []) {
    labelsByUrn[result.urn] = toLabel(result);
  }
  return labelsByUrn;
}

// POST /v1/classifications/lookup — URNs only, no post content leaves the browser.
export async function lookupViaService(urns, serviceUrl) {
  const response = await fetch(`${baseUrl(serviceUrl)}/v1/classifications/lookup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ urns }),
  });
  if (!response.ok) {
    throw new Error(`Service /lookup returned ${response.status}`);
  }
  const data = await response.json();

  const labelsByUrn = {};
  for (const [urn, result] of Object.entries(data.labels || {})) {
    labelsByUrn[urn] = toLabel(result);
  }
  return labelsByUrn;
}

// POST /v1/classifications/contribute — share labels produced client-side.
export async function contributeToService(labelsByUrn, serviceUrl) {
  const contributions = Object.entries(labelsByUrn).map(([urn, label]) => ({
    urn,
    category: label.category,
    confidence: label.confidence,
    model_name: label.modelName,
    taxonomy_version: label.taxonomyVersion,
  }));
  if (contributions.length === 0) return;

  const response = await fetch(`${baseUrl(serviceUrl)}/v1/classifications/contribute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ contributions }),
  });
  if (!response.ok) {
    throw new Error(`Service /contribute returned ${response.status}`);
  }
}
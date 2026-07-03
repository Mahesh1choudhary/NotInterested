// Classification via the user's own OpenAI-compatible API key (OpenAI, Groq,
// Gemini's OpenAI endpoint, etc.). Mirrors the service-side prompt in
// service/app_src/llm/llm_prompts.py.
import { CATEGORIES, TAXONOMY_VERSION, isValidCategory } from "./taxonomy.js";

function buildSystemPrompt() {
  const taxonomyBlock = Object.entries(CATEGORIES)
    .map(([key, value]) => `- ${key}: ${value.description}`)
    .join("\n");

  return `You classify LinkedIn feed posts into exactly one category each.

Categories:
${taxonomyBlock}

Rules:
- Return a JSON object: {"classifications": [{"post_index": <int>, "category": "<category>", "confidence": "high"|"medium"|"low"}]}.
- Return exactly one classification per input post, using the post's 0-based index as post_index.
- Pick the single best-fitting category. If a post fits multiple, choose the one describing its PRIMARY intent.
- Use confidence "high" only when the category is unambiguous, "medium" when reasonably clear, "low" when guessing.
- If nothing fits clearly, use category "other" with confidence "low".
- Posts may be in any language; classify by meaning, not language.`;
}

function buildUserMessage(posts) {
  const blocks = posts.map(
    (post, index) => `[${index}] (author: ${post.authorType || "unknown"})\n${post.text}`
  );
  return "Classify the following posts:\n\n" + blocks.join("\n\n---\n\n");
}

export async function classifyWithByok(posts, byokConfig) {
  const response = await fetch(`${byokConfig.baseUrl.replace(/\/$/, "")}/chat/completions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": `Bearer ${byokConfig.apiKey}`,
    },
    body: JSON.stringify({
      model: byokConfig.model,
      temperature: 0,
      response_format: { type: "json_object" },
      messages: [
        { role: "system", content: buildSystemPrompt() },
        { role: "user", content: buildUserMessage(posts) },
      ],
    }),
  });

  if (!response.ok) {
    throw new Error(`BYOK provider returned ${response.status}: ${await response.text()}`);
  }

  const data = await response.json();
  const content = data.choices?.[0]?.message?.content;
  if (!content) {
    throw new Error("BYOK provider returned no content");
  }

  let parsed;
  try {
    parsed = JSON.parse(content);
  } catch (e) {
    throw new Error(`BYOK provider returned invalid JSON: ${content.slice(0, 200)}`);
  }

  const labelsByUrn = {};
  for (const item of parsed.classifications || []) {
    const index = item.post_index;
    if (!Number.isInteger(index) || index < 0 || index >= posts.length) continue;
    const urn = posts[index].urn;
    if (labelsByUrn[urn]) continue; // duplicate index — keep first
    labelsByUrn[urn] = {
      category: isValidCategory(item.category) ? item.category : "other",
      confidence: ["high", "medium", "low"].includes(item.confidence) ? item.confidence : "low",
      modelName: byokConfig.model,
      taxonomyVersion: TAXONOMY_VERSION,
    };
  }
  return labelsByUrn;
}
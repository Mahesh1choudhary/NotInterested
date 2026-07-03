# NotInterested — extension

Chrome extension (Manifest V3), no build step — plain JS + ES modules.

## Load it

1. Open `chrome://extensions`
2. Enable **Developer mode** (top right)
3. **Load unpacked** → select this `extension/` folder
4. Open the popup (toolbar icon), pick a provider:
   - **My own API key** — any OpenAI-compatible endpoint (OpenAI, Groq, Gemini's OpenAI endpoint). Custom base URLs must also be listed in `manifest.json` → `host_permissions`.
   - **NotInterested service** — run the backend (`python -m service.app_src.main`) and keep the default `http://localhost:8009`.
5. Untick the categories you don't want to see, then scroll your LinkedIn feed.

Filtering only activates when at least one category is unticked. Hidden posts collapse to a one-line stub with a **Show anyway** button. If classification fails, posts fail open (stay visible).

## Layout

```
manifest.json
src/
├── content/content_main.js     # DOM: MutationObserver, post extraction, hide/show
├── background/service_worker.js# message hub — all network runs here (CORS-free)
├── classification/
│   ├── taxonomy.js             # categories — MIRROR of the service schema, keep in sync
│   ├── settings.js             # defaults + storage access
│   ├── classifier.js           # cache → shared lookup → provider → contribute
│   ├── provider_byok.js        # user's own OpenAI-compatible key
│   └── provider_service.js     # NotInterested backend client
├── cache/label_cache.js        # per-URN labels in chrome.storage.local
└── popup/                      # settings UI
```

## Maintenance notes

- **LinkedIn selectors drift.** All selectors live in one block at the top of `content_main.js` — when the feed stops being detected, that's the place to fix.
- **Taxonomy sync.** `taxonomy.js` must match `service/app_src/llm/classification_schemas.py` (categories + `TAXONOMY_VERSION`). Bump both together.
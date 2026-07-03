// Content script: watches the LinkedIn feed, extracts posts, asks the
// background worker for labels, and hides posts outside the user's chosen
// categories. Plain script (no modules) — content scripts can't use ES
// modules; all network/caching logic lives in the background worker.
(() => {
  if (window.__notInterestedLoaded) return;
  window.__notInterestedLoaded = true;

  // --- LinkedIn DOM selectors -----------------------------------------------
  // These WILL drift as LinkedIn ships obfuscated markup changes; keep every
  // selector in this block so fixes are one-place edits.
  const POST_SELECTOR = 'div[data-urn^="urn:li:activity"], div[data-id^="urn:li:activity"]';
  const TEXT_SELECTORS = [
    ".update-components-text",
    ".feed-shared-update-v2__description",
    ".feed-shared-inline-show-more-text",
  ];
  const ACTOR_COMPANY_SELECTOR = '.update-components-actor a[href*="/company/"]';
  const MAX_TEXT_CHARS = 1500;
  const BATCH_DEBOUNCE_MS = 400;

  const ALL_CATEGORY_COUNT = 10; // keep in sync with taxonomy.js

  // urn -> { node, label, overridden }
  const knownPosts = new Map();
  let pendingPosts = [];
  let debounceTimer = null;
  let settings = { paused: false, allowedCategories: null }; // null = not loaded yet

  // --- settings --------------------------------------------------------------

  async function loadSettings() {
    const stored = await chrome.storage.local.get("settings");
    const s = stored.settings || {};
    settings = {
      paused: s.paused || false,
      allowedCategories: s.allowedCategories || null,
    };
  }

  function isFilteringActive() {
    return (
      !settings.paused &&
      Array.isArray(settings.allowedCategories) &&
      settings.allowedCategories.length < ALL_CATEGORY_COUNT
    );
  }

  function isAllowed(category) {
    if (!isFilteringActive()) return true;
    return settings.allowedCategories.includes(category);
  }

  chrome.storage.onChanged.addListener((changes, area) => {
    if (area === "local" && changes.settings) {
      loadSettings().then(reapplyAll);
    }
  });

  // --- post extraction ---------------------------------------------------------

  function extractUrn(node) {
    return node.getAttribute("data-urn") || node.getAttribute("data-id") || null;
  }

  function extractText(node) {
    for (const selector of TEXT_SELECTORS) {
      const el = node.querySelector(selector);
      if (el && el.innerText.trim()) {
        return el.innerText.trim().slice(0, MAX_TEXT_CHARS);
      }
    }
    return (node.innerText || "").trim().slice(0, MAX_TEXT_CHARS);
  }

  function extractAuthorType(node) {
    if (node.querySelector(ACTOR_COMPANY_SELECTOR)) return "company";
    return "person";
  }

  // --- hide/show UI --------------------------------------------------------------

  function ensureStub(node) {
    let stub = node.previousElementSibling;
    if (stub && stub.classList && stub.classList.contains("ni-stub")) return stub;

    stub = document.createElement("div");
    stub.className = "ni-stub";
    stub.style.cssText =
      "padding:8px 16px;margin:0 0 8px 0;border-radius:8px;background:#f3f2ef;" +
      "color:#666;font-size:13px;display:flex;justify-content:space-between;align-items:center;";
    node.parentNode.insertBefore(stub, node);
    return stub;
  }

  function removeStub(node) {
    const stub = node.previousElementSibling;
    if (stub && stub.classList && stub.classList.contains("ni-stub")) stub.remove();
  }

  function collapsePost(urn, node, text) {
    node.style.display = "none";
    const stub = ensureStub(node);
    stub.textContent = "";

    const label = document.createElement("span");
    label.textContent = text;
    stub.appendChild(label);

    const showButton = document.createElement("button");
    showButton.textContent = "Show anyway";
    showButton.style.cssText =
      "border:none;background:none;color:#0a66c2;cursor:pointer;font-size:13px;font-weight:600;";
    showButton.addEventListener("click", () => {
      const entry = knownPosts.get(urn);
      if (entry) entry.overridden = true;
      restorePost(node);
    });
    stub.appendChild(showButton);
  }

  function restorePost(node) {
    node.style.display = "";
    removeStub(node);
  }

  function applyLabel(urn) {
    const entry = knownPosts.get(urn);
    if (!entry || !entry.node.isConnected) return;

    if (entry.overridden || settings.paused) {
      restorePost(entry.node);
      return;
    }

    if (!entry.label) {
      // Not classified yet: hide-by-default only while filtering is active.
      if (isFilteringActive()) {
        collapsePost(urn, entry.node, "Classifying…");
      }
      return;
    }

    if (isAllowed(entry.label.category)) {
      restorePost(entry.node);
    } else {
      collapsePost(urn, entry.node, `Hidden: ${entry.label.category.replace(/_/g, " ")}`);
    }
  }

  function reapplyAll() {
    for (const urn of knownPosts.keys()) applyLabel(urn);
  }

  // --- classification round-trip ---------------------------------------------------

  function queuePost(post) {
    pendingPosts.push(post);
    if (debounceTimer) clearTimeout(debounceTimer);
    debounceTimer = setTimeout(flushPending, BATCH_DEBOUNCE_MS);
  }

  function flushPending() {
    debounceTimer = null;
    if (pendingPosts.length === 0) return;
    const batch = pendingPosts;
    pendingPosts = [];

    chrome.runtime.sendMessage({ type: "CLASSIFY_POSTS", posts: batch }, (response) => {
      if (chrome.runtime.lastError || !response) {
        console.warn("[NotInterested] classification message failed:", chrome.runtime.lastError);
        // Fail open: show the posts rather than leaving them hidden.
        for (const post of batch) {
          const entry = knownPosts.get(post.urn);
          if (entry && !entry.label) restorePost(entry.node);
        }
        return;
      }
      for (const [urn, label] of Object.entries(response.labels || {})) {
        const entry = knownPosts.get(urn);
        if (entry) entry.label = label;
        applyLabel(urn);
      }
      // Posts the provider failed to label: fail open.
      for (const post of batch) {
        const entry = knownPosts.get(post.urn);
        if (entry && !entry.label) restorePost(entry.node);
      }
    });
  }

  function discoverPost(node) {
    const urn = extractUrn(node);
    if (!urn || knownPosts.has(urn)) return;

    const text = extractText(node);
    if (!text) return; // no text to classify (pure image/video) — leave visible

    knownPosts.set(urn, { node, label: null, overridden: false });
    applyLabel(urn); // hides it behind "Classifying…" if filtering is active
    queuePost({ urn, text, authorType: extractAuthorType(node) });
  }

  function scan(root) {
    if (root.matches && root.matches(POST_SELECTOR)) discoverPost(root);
    if (root.querySelectorAll) {
      for (const node of root.querySelectorAll(POST_SELECTOR)) discoverPost(node);
    }
  }

  // --- boot -----------------------------------------------------------------------

  loadSettings().then(() => {
    scan(document.body);

    const observer = new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        for (const added of mutation.addedNodes) {
          if (added.nodeType === Node.ELEMENT_NODE) scan(added);
        }
      }
    });
    observer.observe(document.body, { childList: true, subtree: true });
  });
})();
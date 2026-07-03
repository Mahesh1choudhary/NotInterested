# NotInterested

**Your LinkedIn feed, on your terms.**

NotInterested is a browser extension that classifies every post in your LinkedIn feed — job openings, referrals, personal milestones, company promos, memes, thought-leadership — and shows you only the categories *you* choose. Everything else quietly disappears.

> 🚧 **Status: early development.** The MVP (extension with bring-your-own-API-key) is being built. Star/watch the repo to follow along.

## Why

LinkedIn's feed mixes everything together: while you're job hunting, you wade through engagement bait; while you're just browsing, you drown in "We're hiring!" posts. LinkedIn decides what you see. NotInterested hands that decision back to you:

- 🔍 **Job hunting?** Show only job openings and referral posts.
- 🧠 **Here to learn?** Keep thought-leadership and educational content, hide the rest.
- 🎉 **Just browsing?** Filter out the noise, keep what you actually enjoy.

## How it works

1. The extension watches your feed as you scroll and extracts each post's text (locally, in your browser).
2. Each post is classified into a category using an LLM.
3. Posts outside your selected categories are hidden — with a one-line stub so you can always reveal them.
4. Results are cached per post, so nothing is ever classified twice.

### Choose how classification runs

| Mode | Cost | Privacy |
|---|---|---|
| **Bring your own API key** | Your own LLM usage (fractions of a cent per post) | Post text goes only to *your* LLM provider |
| **Tiny local model** *(planned)* | Free | Nothing leaves your browser |
| **Hosted service** *(planned)* | Paid tier | Best-quality models, zero setup |

### The clever part: shared classifications *(planned)*

A LinkedIn post is identical for everyone who sees it. So once *anyone's* extension has classified a post, nobody else needs to spend an LLM call on it. Users can opt in to contribute their results — just the post ID, the label, and which model produced it, **never the post content** — and the service merges labels from multiple users and models by weighted consensus. The more people use it, the faster and cheaper it gets for everyone.

## Privacy principles

- **Post content never leaves your machine** except to the LLM provider you explicitly configured.
- **Contributions are labels only** — post ID + category + model name. No post text, no author info.
- Contributing is **opt-in**.
- Filtering happens entirely in your own browser view; nothing is posted, clicked, or changed on LinkedIn itself.

## Project structure

```
├── extension/    # the browser extension (Chrome, Manifest V3)
├── service/      # central classification & label-sharing service (phase 2+)
└── DESIGN_NOTES.md  # full architecture & design decisions
```

## Roadmap

- [ ] **MVP** — extension with bring-your-own-API-key, local caching, category picker
- [ ] **Shared cache** — read-only lookups against the central service
- [ ] **Contributions** — opt-in label sharing with weighted-consensus aggregation
- [ ] **Tiny local model** — free, fully-private in-browser classification
- [ ] **Hosted tier** — zero-setup classification with top-tier models

## Note

This project modifies only your local view of LinkedIn, similar to ad blockers and other feed-filtering extensions. It does not scrape, store, or republish LinkedIn content.
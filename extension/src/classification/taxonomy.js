// Mirror of service/app_src/llm/classification_schemas.py — keep in sync.
// Bump TAXONOMY_VERSION together with the service when categories change.
export const TAXONOMY_VERSION = 1;

export const CATEGORIES = {
  job_opening: {
    label: "Job openings",
    description: "Hiring announcements: 'we are hiring', open roles, links to job applications.",
  },
  referral: {
    label: "Referrals",
    description: "Offering to refer candidates, or asking for a referral to a company.",
  },
  personal_milestone: {
    label: "Personal milestones",
    description: "New job, promotion, work anniversary, graduation, certification, personal achievement.",
  },
  company_promotion: {
    label: "Company promotions",
    description: "Product launches, company marketing, press releases, feature announcements.",
  },
  thought_leadership: {
    label: "Thought leadership",
    description: "Opinions, career advice, industry insights, lessons learned, hot takes.",
  },
  educational: {
    label: "Educational",
    description: "Tutorials, how-tos, courses, learning resources, technical explanations.",
  },
  event: {
    label: "Events",
    description: "Webinars, conferences, meetups, hackathons - announcements or recaps.",
  },
  meme_humor: {
    label: "Memes & humor",
    description: "Jokes, memes, satire, engagement-bait humor.",
  },
  poll: {
    label: "Polls",
    description: "Posts whose primary content is a poll / asking readers to vote.",
  },
  other: {
    label: "Everything else",
    description: "Anything that does not clearly fit one of the categories above.",
  },
};

export const ALL_CATEGORY_KEYS = Object.keys(CATEGORIES);

export function isValidCategory(category) {
  return Object.prototype.hasOwnProperty.call(CATEGORIES, category);
}
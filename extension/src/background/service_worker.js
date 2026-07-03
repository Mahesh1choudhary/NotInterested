import { classifyPosts } from "../classification/classifier.js";

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "CLASSIFY_POSTS") {
    classifyPosts(message.posts)
      .then((labels) => sendResponse({ labels }))
      .catch((e) => {
        console.error("[NotInterested] classify failed:", e);
        sendResponse({ labels: {}, error: String(e) });
      });
    return true; // keep the message channel open for the async response
  }
});
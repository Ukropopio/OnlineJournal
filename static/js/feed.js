// Shared feed behaviour for the Home and Profile pages:
//  - createArticleCardHTML(): the card markup for posts loaded via "Load More".
//    It must stay identical to the `article_card` macro in templates/_components.html,
//    which renders the first page on the server.
//  - initLoadMore(): pagination against the existing API.
//  - relative timestamps and the "Copy link" post-menu action.
import { escapeHtml, formatDate, formatRelativeDate } from "./utils.js";

const MORE_ICON =
  '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/></svg>';

const HEART_ICON =
  '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>';
const HEART_OFF_ICON =
  '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/><path d="m3 3 18 18"/></svg>';
const EYE_ICON =
  '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>';
const COMMENT_ICON =
  '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg>';

// Article responses carry no comment count, so ask the comments API for the total.
export function loadCommentCounts(root = document) {
  root.querySelectorAll("[data-comment-count]:empty").forEach(async (el) => {
    try {
      const response = await fetch(
        `/api/articles/${el.dataset.commentCount}/comments?limit=1`,
      );
      if (!response.ok) return;
      el.textContent = (await response.json()).total;
    } catch (error) {
      console.error("Error loading comment count:", error);
    }
  });
}

export function createArticleCardHTML(article) {
  const author = article.author;
  const userUrl = `/users/${author.id}/articles`;
  const articleUrl = `/articles/${article.id}`;

  return `
<article class="post-card" data-article-id="${article.id}">
  <div class="post-card__head">
    <a href="${userUrl}" tabindex="-1" aria-hidden="true">
      <img class="post-card__avatar" src="${escapeHtml(author.image_path)}" alt="" width="40" height="40" loading="lazy">
    </a>
    <div class="post-card__who">
      <a class="post-card__author" href="${userUrl}">${escapeHtml(author.username)}</a>
      <time class="post-card__time" datetime="${escapeHtml(article.date_posted)}" title="${escapeHtml(formatDate(article.date_posted))}">${escapeHtml(formatRelativeDate(article.date_posted))}</time>
    </div>
    <div class="dropdown">
      <button type="button" class="icon-btn" data-bs-toggle="dropdown" aria-expanded="false" aria-label="Post actions">${MORE_ICON}</button>
      <ul class="dropdown-menu dropdown-menu-end">
        <li><a class="dropdown-item" href="${articleUrl}">Open post</a></li>
        <li><button type="button" class="dropdown-item" data-copy-link="${articleUrl}">Copy link</button></li>
      </ul>
    </div>
  </div>
  <h2 class="post-card__title"><a href="${articleUrl}">${escapeHtml(article.title)}</a></h2>
  <p class="post-card__text">${escapeHtml(article.content)}</p>
  <div class="post-stats">
    <button type="button" class="post-stats__item" data-react="likes" data-article="${article.id}" aria-label="Like">${HEART_ICON} <span>${article.likes ?? ""}</span></button>
    <button type="button" class="post-stats__item" data-react="dislikes" data-article="${article.id}" aria-label="Dislike">${HEART_OFF_ICON} <span>${article.dislikes ?? ""}</span></button>
    <span class="post-stats__item" title="Views">${EYE_ICON} <span>${article.views}</span><span class="visually-hidden"> views</span></span>
    <a class="post-stats__item" href="${articleUrl}#comments" title="Comments">${COMMENT_ICON} <span data-comment-count="${article.id}"></span><span class="visually-hidden"> comments</span></a>
  </div>
</article>`;
}

// Server-rendered cards carry an absolute date as a no-JS fallback; show relative time instead.
export function hydrateTimes(root = document) {
  root.querySelectorAll("time.post-card__time[datetime]").forEach((el) => {
    el.textContent = formatRelativeDate(el.getAttribute("datetime"));
  });
}

// navigator.clipboard only exists on https and localhost; fall back for plain-http setups.
async function copyText(text) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text);
    return;
  }
  const field = document.createElement("textarea");
  field.value = text;
  field.setAttribute("readonly", "");
  field.style.position = "fixed";
  field.style.opacity = "0";
  document.body.appendChild(field);
  field.select();
  const copied = document.execCommand("copy");
  field.remove();
  if (!copied) throw new Error("Copy command was rejected");
}

function initCopyLink() {
  document.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-copy-link]");
    if (!button) return;

    const original = button.textContent;
    try {
      const url = new URL(button.dataset.copyLink, window.location.origin).href;
      await copyText(url);
      button.textContent = "Link copied";
    } catch (error) {
      console.error("Could not copy link:", error);
      button.textContent = "Copy failed";
    }
    setTimeout(() => {
      button.textContent = original;
    }, 1500);
  });
}
import { getToken } from "./auth.js";

export function initReactions() {
  document.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-react]");
    if (!button) return;

    const token = getToken();
    if (!token) {
      window.location.href = "/login";
      return;
    }

    const { react, article } = button.dataset;
    button.disabled = true;
    try {
      const response = await fetch(`/api/articles/${article}/${react}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.status === 401) {
        window.location.href = "/login";
        return;
      }
      if (!response.ok) throw new Error("Reaction failed");
      const data = await response.json();
      for (const key of ["likes", "dislikes"]) {
        const counter = button.parentElement.querySelector(`[data-react="${key}"] span`);
        counter.textContent = data[key];
      }
    } catch (error) {
      console.error("Error sending reaction:", error);
    } finally {
      button.disabled = false;
    }
  });
}

// Pagination: `endpoint` is the list API (e.g. /api/articles); `offset` is the number of
// posts the server already rendered.
export function initLoadMore({ container, button, endpoint, limit, offset, hasMore }) {
  hydrateTimes(container);
  loadCommentCounts(container);
  initCopyLink();
  initReactions();

  if (!button) return;

  const label = button.textContent;
  let currentOffset = offset;
  let more = hasMore;

  async function loadMore() {
    if (!more) return;

    button.disabled = true;
    button.textContent = "Loading...";

    let errorOccurred = false;

    try {
      const response = await fetch(`${endpoint}?skip=${currentOffset}&limit=${limit}`);

      if (!response.ok) {
        throw new Error("Failed to fetch posts");
      }

      const data = await response.json();

      for (const article of data.articles) {
        container.insertAdjacentHTML("beforeend", createArticleCardHTML(article));
      }

      loadCommentCounts(container);
      currentOffset += data.articles.length;
      more = data.has_more;

      if (!more) {
        button.classList.add("d-none");
      }
    } catch (error) {
      errorOccurred = true;
      console.error("Error loading posts:", error);
      button.textContent = "Error - Click to Retry";
      button.disabled = false;
    } finally {
      if (!errorOccurred && more) {
        button.disabled = false;
        button.textContent = label;
      }
    }
  }

  button.addEventListener("click", loadMore);
}

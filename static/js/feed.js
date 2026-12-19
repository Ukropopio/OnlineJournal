// Shared feed behaviour for the Home and Profile pages:
//  - createArticleCardHTML(): the card markup for posts loaded via "Load More".
//    It must stay identical to the `article_card` macro in templates/_components.html,
//    which renders the first page on the server.
//  - initLoadMore(): pagination against the existing API.
//  - relative timestamps and the "Copy link" post-menu action.
import { escapeHtml, formatDate, formatRelativeDate } from "./utils.js";

const MORE_ICON =
  '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/></svg>';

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

// Pagination: `endpoint` is the list API (e.g. /api/articles); `offset` is the number of
// posts the server already rendered.
export function initLoadMore({ container, button, endpoint, limit, offset, hasMore }) {
  hydrateTimes(container);
  initCopyLink();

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

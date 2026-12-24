// Comments on the article page: list, "Load more", create and delete.
import { getCurrentUser, getToken } from "./auth.js";
import {
  escapeHtml,
  formatDate,
  formatRelativeDate,
  getErrorMessage,
  hideModal,
  showModal,
} from "./utils.js";

const NETWORK_ERROR =
  "Network error. Please check your connection and try again.";

function createCommentHTML(comment, currentUser) {
  const author = comment.author;
  const userUrl = `/users/${author.id}/articles`;
  const deleteButton =
    currentUser && currentUser.id === comment.author_id
      ? `<button type="button" class="btn btn-sm btn-outline-danger" data-delete-comment="${comment.id}">Delete</button>`
      : "";

  return `
<article class="comments__item" data-comment-id="${comment.id}">
  <div class="post-card__head">
    <a href="${userUrl}" tabindex="-1" aria-hidden="true">
      <img class="post-card__avatar" src="${escapeHtml(author.image_path)}" alt="" width="40" height="40" loading="lazy">
    </a>
    <div class="post-card__who">
      <a class="post-card__author" href="${userUrl}">${escapeHtml(author.username)}</a>
      <time class="post-card__time" datetime="${escapeHtml(comment.date_posted)}" title="${escapeHtml(formatDate(comment.date_posted))}">${escapeHtml(formatRelativeDate(comment.date_posted))}</time>
    </div>
    ${deleteButton}
  </div>
  <p class="post-card__text">${escapeHtml(comment.content)}</p>
</article>`;
}

function showError(message) {
  document.getElementById("errorMessage").textContent = message;
  showModal("errorModal");
}

export async function initComments({ articleId }) {
  const endpoint = `/api/articles/${articleId}/comments`;
  const form = document.getElementById("commentForm");
  const list = document.getElementById("commentsList");
  const empty = document.getElementById("commentsEmpty");
  const loadMoreButton = document.getElementById("loadMoreComments");
  const confirmButton = document.getElementById("confirmDeleteComment");
  const loadMoreLabel = loadMoreButton.textContent;

  const currentUser = await getCurrentUser();
  let offset = 0;
  let latestRequest = 0;
  let pendingDeleteId = null;
  let retryReset = true;

  if (currentUser) {
    form.classList.remove("d-none");
  } else {
    document.getElementById("commentSignIn").classList.remove("d-none");
  }

  // reset = true reloads the list from the newest comment.
  async function loadComments({ reset = false } = {}) {
    const request = ++latestRequest;
    const skip = reset ? 0 : offset;
    loadMoreButton.disabled = true;
    loadMoreButton.textContent = "Loading...";

    try {
      const response = await fetch(`${endpoint}?skip=${skip}`);
      if (!response.ok) throw new Error("Failed to fetch comments");
      const data = await response.json();

      // A newer request has started: drop this stale result.
      if (request !== latestRequest) return;

      if (reset) list.innerHTML = "";

      for (const comment of data.comments) {
        // Comments posted by others shift the pages, so skip repeats.
        if (list.querySelector(`[data-comment-id="${comment.id}"]`)) continue;
        list.insertAdjacentHTML(
          "beforeend",
          createCommentHTML(comment, currentUser),
        );
      }

      const count = document.querySelector(`[data-comment-count="${articleId}"]`);
      if (count) count.textContent = data.total;
      offset = skip + data.comments.length;
      empty.classList.toggle("d-none", data.total > 0);
      loadMoreButton.classList.toggle("d-none", !data.has_more);
      loadMoreButton.textContent = loadMoreLabel;
      loadMoreButton.disabled = false;
    } catch (error) {
      if (request !== latestRequest) return;
      console.error("Error loading comments:", error);
      retryReset = reset;
      loadMoreButton.classList.remove("d-none");
      loadMoreButton.textContent = "Error - Click to Retry";
      loadMoreButton.disabled = false;
    }
  }

  loadMoreButton.addEventListener("click", () => {
    const isRetry = loadMoreButton.textContent !== loadMoreLabel;
    loadComments({ reset: isRetry && retryReset });
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const token = getToken();
    if (!token) {
      window.location.href = "/login";
      return;
    }

    const content = new FormData(form).get("content").trim();
    if (!content) {
      showError("Comment cannot be empty.");
      return;
    }

    const submitButton = form.querySelector('[type="submit"]');
    submitButton.disabled = true;

    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ content }),
      });

      if (response.status === 401) {
        window.location.href = "/login";
        return;
      }

      if (response.ok) {
        form.reset();
        await loadComments({ reset: true });
      } else {
        showError(getErrorMessage(await response.json()));
      }
    } catch (error) {
      showError(NETWORK_ERROR);
    } finally {
      submitButton.disabled = false;
    }
  });

  list.addEventListener("click", (event) => {
    const button = event.target.closest("[data-delete-comment]");
    if (!button) return;

    pendingDeleteId = button.dataset.deleteComment;
    showModal("deleteCommentModal");
  });

  confirmButton.addEventListener("click", async () => {
    const token = getToken();
    if (!token) {
      window.location.href = "/login";
      return;
    }

    confirmButton.disabled = true;

    try {
      const response = await fetch(`${endpoint}/${pendingDeleteId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });

      if (response.status === 401) {
        window.location.href = "/login";
        return;
      }

      hideModal("deleteCommentModal");

      if (response.status !== 204) {
        showError(getErrorMessage(await response.json()));
      }
      // Reload on 404 too: the comment is already gone.
      await loadComments({ reset: true });
    } catch (error) {
      hideModal("deleteCommentModal");
      showError(NETWORK_ERROR);
    } finally {
      confirmButton.disabled = false;
    }
  });

  await loadComments({ reset: true });
}

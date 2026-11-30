const panel = document.getElementById("pro-search-admin");
const token = document.getElementById("pro-search-admin-token");
const status = document.getElementById("pro-search-admin-status");

panel.addEventListener("submit", async (event) => {
  event.preventDefault();
  const body = new FormData(event.target, event.submitter);
  event.submitter.disabled = true;
  try {
    const response = await fetch(window.location.href, {
      method: "POST",
      body,
      headers: { "X-Admin-Token": token.value },
    });
    if (!response.ok) throw new Error("Update refused");
    window.location.reload();
  } catch {
    status.textContent = status.dataset.error;
    event.submitter.disabled = false;
  }
});

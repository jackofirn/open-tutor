// Show that a form is being sent, and stop a second click from sending it twice.
document.addEventListener("submit", (event) => {
  const button = event.target.querySelector("button");
  if (!button) return;
  if (event.target.dataset.wait) button.textContent = event.target.dataset.wait;
  setTimeout(() => { button.disabled = true; });
});
// The back button can restore a page with its button still disabled.
window.addEventListener("pageshow", (event) => { if (event.persisted) location.reload(); });

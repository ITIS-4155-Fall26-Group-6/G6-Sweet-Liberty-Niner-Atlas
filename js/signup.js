const form = document.getElementById("signup-form");
const submitBtn = document.getElementById("submit-btn");
const errorBox = document.getElementById("error-message");

const showError = (message) => {
  errorBox.textContent = message;
  errorBox.classList.add("visible");
};

const hideError = () => {
  errorBox.classList.remove("visible");
};

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideError();

  const username = document.getElementById("username").value.trim();
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;
  const confirmPassword = document.getElementById("confirm-password").value;

  if (!username || !email || !password) {
    showError("Please fill out all fields.");
    return;
  }

  // Confirm-password is a client-side-only check — the backend
  // schema (AccountValidation) has no confirm_password field.
  if (password !== confirmPassword) {
    showError("Passwords do not match.");
    return;
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Creating Account...";

  try {
    const response = await fetch(`${API_BASE_URL}/create_account`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, email, password }),
    });

    // 201 is the only success case; everything else falls through
    // to the error handling below.
    if (response.status === 201) {
      window.location.href = "login.html";
      return;
    }

    const data = await response.json().catch(() => ({}));

    if (response.status === 409) {
      // Backend's duplicate-username/email conflict
      showError(data.detail || "Username or email already exists.");
    } else {
      showError(data.detail || "Something went wrong. Please try again.");
    }
  } catch (err) {
    // fetch() throws on network failure (server down, no CORS, etc.),
    // not on 4xx/5xx responses — those are handled above.
    showError("Could not reach the server. Please try again later.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Create Account";
  }
});

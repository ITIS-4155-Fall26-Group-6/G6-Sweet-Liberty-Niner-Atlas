const form = document.getElementById("login-form");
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
  const password = document.getElementById("password").value;

  if (!username || !password) {
    showError("Please enter your username and password.");
    return;
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Signing In...";

  try {
    const response = await fetch(`${API_BASE_URL}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });

    if (response.status === 200) {
      const info = await response.json();
      const token = info.access_token;
      localStorage.setItem("authToken", token);

      window.location.href = "calendar.html";
      return;
    }

    // Backend returns 401 for both "user not found" and "wrong
    // password", so the detail text is what the user actually sees.
    const data = await response.json().catch(() => ({}));
    showError(data.detail || "The Username or Password is incorrect.");
  } catch (err) {
    showError("Could not reach the server. Please try again later.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Sign In";
  }
});

// Work in progress for auto logout if token expires



(() => {
    const TOKEN_KEY = "authToken";
    const CHECK_INTERVAL = 60 * 60 * 1000; // 1 hour

    const currentPage =
        window.location.pathname.split("/").pop() || "index.html";

    const publicPages = [
        "index.html",
        "login.html",
        "signup.html"
    ];

    // Only protect pages requiring authentication.
    if (publicPages.includes(currentPage)) return;

    function logout() {
        localStorage.removeItem(TOKEN_KEY);
        window.location.replace("index.html");
    }

    function checkSession() {
        const token = localStorage.getItem(TOKEN_KEY);

        if (!token) {
            logout();
            return false;
        }

        try {
            const payload = JSON.parse(
                atob(
                    token.split(".")[1]
                        .replace(/-/g, "+")
                        .replace(/_/g, "/")
                )
            );

            if (!payload.exp) {
                logout();
                return false;
            }

            const expirationTime = payload.exp * 1000;
            const remainingTime = expirationTime - Date.now();

            if (remainingTime <= 0) {
                logout();
                return false;
            }

            return remainingTime;

        } catch (error) {
            logout();
            return false;
        }
    }

    // Initial check when page loads.
    const remainingTime = checkSession();

    if (remainingTime === false) return;

    // Check every hour.
    const interval = setInterval(checkSession, CHECK_INTERVAL);

    // Redirect at the actual expiration timestamp.
    const expirationTimer = setTimeout(checkSession,remainingTime);

    // Check again if the user returns to the browser.
    document.addEventListener("visibilitychange", () => {
        if (!document.hidden) {
            checkSession();
        }
    });

    // Check if another tab logs the user out.
    window.addEventListener("storage", (event) => {
        if (event.key === TOKEN_KEY && !event.newValue) {
            logout();
        }
    });

})();

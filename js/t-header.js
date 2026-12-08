class THeader extends HTMLElement {
  connectedCallback() {
    const currentPage =
      window.location.pathname.split("/").pop() || "index.html";

    const isAuthPage =
      currentPage === "index.html" ||
      currentPage === "login.html" ||
      currentPage === "signup.html";

    // redirects user when they dont have a valid token (ensuures functionality doesnt start on AuthPages)
    const token = localStorage.getItem("authToken");
    if (!token && !isAuthPage) {
      window.location.href = "index.html";
    }

    const isActive = (page) => {
      return currentPage.includes(page) ? "active" : "";
    };

    /*
     * Authentication pages use a simplified header.
     * No Home / Calendar / Events / Resources navigation.
     */

    // const isAuthPage =
    //   currentPage === "index.html" ||
    //   currentPage === "login.html" ||
    //   currentPage === "signup.html";

    /* =====================================================
           HEADER STYLES
           ===================================================== */

    if (!document.getElementById("t-header-styles")) {
      const style = document.createElement("style");

      style.id = "t-header-styles";

      style.textContent = `

                /* =====================================================
                   HEADER
                   ===================================================== */

                .t-header {

                    position: sticky;

                    top: 0;

                    z-index: 1000;

                    width: 100%;

                    border-bottom:
                        1px solid var(--border);

                    background:
                        var(--header-background);

                    backdrop-filter:
                        blur(12px);

                    -webkit-backdrop-filter:
                        blur(12px);

                    transition:
                        background 0.2s ease,
                        border-color 0.2s ease;

                }


                .t-header__inner {

                    width:
                        min(1600px, 96%);

                    min-height:
                        70px;

                    margin:
                        0 auto;

                    display:
                        flex;

                    align-items:
                        center;

                    justify-content:
                        space-between;

                    gap:
                        24px;

                }


                /* =====================================================
                   BRAND
                   ===================================================== */

                .t-header__brand {

                    display:
                        flex;

                    align-items:
                        center;

                    gap:
                        6px;

                    color:
                        var(--text-primary);

                    text-decoration:
                        none;

                    font-family:
                        "Poppins",
                        sans-serif;

                    font-size:
                        20px;

                    font-weight:
                        600;

                    letter-spacing:
                        -0.5px;

                    white-space:
                        nowrap;

                }


                .t-header__brand span {

                    color:
                        var(--niner-light-green);

                }   


                /* =====================================================
                   NAVIGATION
                   ===================================================== */

                .t-header__nav {

                    display:
                        flex;

                    align-items:
                        center;

                    gap:
                        4px;

                }


                .t-header__nav a {

                    padding:
                        9px 13px;

                    border-radius:
                        8px;

                    color:
                        var(--text-secondary);

                    text-decoration:
                        none;

                    font-family:
                        "Poppins",
                        sans-serif;

                    font-size:
                        13px;

                    font-weight:
                        500;

                    transition:
                        background 0.15s ease,
                        color 0.15s ease;

                }


                .t-header__nav a:hover {

                    background:
                        var(--calendar-hover);

                    color:
                        var(--text-primary);

                }


                .t-header__nav a.active {

                    background:
                        var(--niner-green);

                    color:
                        #ffffff;

                }


                /* =====================================================
                   RIGHT SIDE
                   ===================================================== */

                .t-header__actions {

                    display:
                        flex;

                    align-items:
                        center;

                    gap:
                        10px;

                }


                /* =====================================================
                   THEME TOGGLE
                   ===================================================== */

                .theme-toggle {

                    width:
                        38px;

                    height:
                        38px;

                    display:
                        flex;

                    align-items:
                        center;

                    justify-content:
                        center;

                    border:
                        1px solid var(--border);

                    border-radius:
                        9px;

                    background:
                        transparent;

                    color:
                        var(--text-primary);

                    font-family:
                        inherit;

                    font-size:
                        17px;

                    cursor:
                        pointer;

                    transition:
                        background 0.15s ease,
                        border-color 0.15s ease,
                        transform 0.15s ease;

                }


                .theme-toggle:hover {

                    background:
                        var(--calendar-hover);

                    border-color:
                        var(--text-muted);

                }


                .theme-toggle:active {

                    transform:
                        scale(0.95);

                }


                /* =====================================================
                   PROFILE
                   ===================================================== */

                .t-header__profile {

                    width:
                        38px;

                    height:
                        38px;

                    display:
                        inline-flex;

                    align-items:
                        center;

                    justify-content:
                        center;

                    flex:
                        0 0 38px;

                    padding:
                        0;

                    border:
                        1px solid var(--border);

                    border-radius:
                        9px;

                    background:
                        transparent;

                    color:
                        var(--text-primary);

                    text-decoration:
                        none;

                    transition:
                        background 0.15s ease,
                        border-color 0.15s ease,
                        color 0.15s ease,
                        transform 0.15s ease;

                }


                .t-header__profile svg {

                    width:
                        21px;

                    height:
                        21px;

                    display:
                        block;

                }


                .t-header__profile:hover {

                    background:
                        var(--calendar-hover);

                    border-color:
                        var(--text-muted);

                    color:
                        var(--text-primary);

                }


                .t-header__profile.active {

                    border-color:
                        var(--niner-green);

                    color:
                        var(--niner-light-green);

                }


                .t-header__profile:active {

                    transform:
                        scale(0.95);

                }


                .theme-toggle:focus-visible,
                .t-header__profile:focus-visible,
                .t-header__auth:focus-visible {

                    outline:
                        2px solid var(--niner-light-green);

                    outline-offset:
                        2px;

                }


                /* =====================================================
                   SIGN IN / JOIN NOW

                   Both are intentionally transparent.
                   ===================================================== */

                .t-header__auth {

                    display:
                        inline-flex;

                    align-items:
                        center;

                    justify-content:
                        center;

                    min-height:
                        38px;

                    padding:
                        8px 15px;

                    border:
                        1px solid var(--border);

                    border-radius:
                        8px;

                    background:
                        transparent;

                    color:
                        var(--text-primary);

                    text-decoration:
                        none;

                    font-family:
                        "Poppins",
                        sans-serif;

                    font-size:
                        13px;

                    font-weight:
                        500;

                    transition:
                        background 0.15s ease,
                        border-color 0.15s ease,
                        color 0.15s ease;

                }


                .t-header__auth:hover {

                    background:
                        var(--calendar-hover);

                    border-color:
                        var(--niner-green);

                    color:
                        var(--text-primary);

                }


                /*
                 * Slight Niner-green accent for Join Now
                 * without giving it a solid background.
                 */

                .t-header__join {

                    border-color:
                        var(--niner-green);

                }


                .t-header__join:hover {

                    background:
                        var(--niner-green);

                    color:
                        #ffffff;

                }


                /* =====================================================
                   AUTHENTICATION PAGE HEADER
                   ===================================================== */

                .t-header__inner.auth-header {

                    /*
                     * The nav is removed in the HTML,
                     * so the logo stays left and account controls
                     * stay right.
                     */

                    justify-content:
                        space-between;

                }


                /* =====================================================
                   MOBILE
                   ===================================================== */

                @media
                (max-width: 850px) {

                    .t-header__inner {

                        flex-wrap:
                            wrap;

                        justify-content:
                            center;

                        padding:
                            10px 0;

                    }


                    .t-header__nav {

                        order:
                            3;

                        width:
                            100%;

                        justify-content:
                            center;

                    }


                    /*
                     * Keep auth page header on one line.
                     */

                    .t-header__inner.auth-header {

                        flex-wrap:
                            nowrap;

                        justify-content:
                            space-between;

                    }

                }


                @media
                (max-width: 520px) {

                    .t-header__nav {

                        gap:
                            0;

                    }


                    .t-header__nav a {

                        padding:
                            8px;

                        font-size:
                            11px;

                    }


                    .t-header__auth {

                        padding:
                            8px 11px;

                        font-size:
                            12px;

                    }

                }

            `;

      document.head.appendChild(style);
    }

    /* =====================================================
           NORMAL NAVIGATION
           ===================================================== */

    const navigation = `

            <nav class="t-header__nav">

                <a
                    href="calendar.html"
                    class="${isActive("calendar.html")}">
                    Calendar
                </a>


                <a
                    href="events.html"
                    class="${isActive("events.html")}">
                    Events
                </a>


                <a
                    href="resources.html"
                    class="${isActive("resources.html")}">
                    Resources
                </a>

                <a
                    href="map.html"
                    class="${isActive("map.html")}">
                    Map
                </a>

            </nav>

        `;

    /* =====================================================
           AUTH BUTTONS

           Don't show "Sign In" when already on login.html.
           Don't show "Join Now" when already on signup.html.
           ===================================================== */

    let authButtons = "";

    if (currentPage === "login.html") {
      authButtons = `

                <a
                    href="signup.html"
                    class="t-header__auth t-header__join">
                    Join Now
                </a>

            `;
    } else if (currentPage === "signup.html") {
      authButtons = `

                <a
                    href="login.html"
                    class="t-header__auth">
                    Sign In
                </a>

            `;
    } else if (currentPage === "index.html") {
      authButtons = `
                <a
                    href="login.html"
                    class="t-header__auth">
                    Sign In
                </a>

            `;
    } else {
      authButtons = `

                <a
                    href="profile.html"
                    class="t-header__profile ${isActive("profile.html")}"
                    aria-label="View profile"
                    title="Profile">
                    <svg
                        viewBox="0 0 24 24"
                        aria-hidden="true"
                        focusable="false"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="1.8"
                        stroke-linecap="round"
                        stroke-linejoin="round">
                        <circle cx="12" cy="7.5" r="3.5"></circle>
                        <path d="M5.5 20v-1.5a6.5 6.5 0 0 1 13 0V20z"></path>
                    </svg>
                </a>

                <button class="t-header__auth" id="logout-button">Logout</button>
            `;
    }

    /* =====================================================
           HEADER HTML
           ===================================================== */

    this.innerHTML = `

            <header class="t-header">

                <div
                    class="
                        t-header__inner
                        ${isAuthPage ? "auth-header" : ""}
                    ">


                    <!-- Logo -->

                    <a
                        class="t-header__brand">

                        <span>Niner</span>
                        Atlas

                    </a>


                    <!--
                        Hide the main navigation entirely
                        on Login and Signup.
                    -->

                    ${isAuthPage ? "" : navigation}


                    <!-- Right Side -->

                    <div class="t-header__actions">


                        <!-- Dark / Light Mode -->

                        <button
                            class="theme-toggle"
                            id="theme-toggle"
                            type="button"
                            aria-label="Change color theme">
                        </button>


                        <!-- Sign In / Join Now -->

                        ${authButtons}


                    </div>

                </div>

            </header>

        `;

    const logoutButton = this.querySelector("#logout-button");
    if (logoutButton) {
      logoutButton.addEventListener("click", async () => {
        const token = localStorage.getItem("authToken");
        try {
          if (token) {
            const response = await fetch(`${API_BASE_URL}/tokenblacklist`, {
              method: "POST",
              headers: {
                Authorization: `Bearer ${token}`,
                "Content-Type": "application/json",
              },
            });

            if (!response.ok) {
              const data = await response.json().catch(() => ({}));
              console.error(
                "Blacklisting failed:",
                data.detail || `HTTP ${response.status}`,
              );
            } else {
              console.log("Token successfully blacklisted.");
            }
          }
        } catch (error) {
          console.error("Error during logout:", error);
        } finally {
          localStorage.removeItem("authToken");
          window.location.href = "index.html";
        }
      });
    }

    /* =====================================================
           THEME TOGGLE
           ===================================================== */

    const themeButton = this.querySelector("#theme-toggle");

    const updateThemeButton = () => {
      const theme = document.documentElement.getAttribute("data-theme");

      if (theme === "dark") {
        themeButton.textContent = "☀";

        themeButton.title = "Switch to light mode";

        themeButton.setAttribute("aria-label", "Switch to light mode");
      } else {
        themeButton.textContent = "☾";

        themeButton.title = "Switch to dark mode";

        themeButton.setAttribute("aria-label", "Switch to dark mode");
      }
    };

    updateThemeButton();

    themeButton.addEventListener("click", () => {
      const currentTheme = document.documentElement.getAttribute("data-theme");

      const newTheme = currentTheme === "dark" ? "light" : "dark";

      document.documentElement.setAttribute("data-theme", newTheme);

      localStorage.setItem("niner-atlas-theme", newTheme);

      updateThemeButton();
    });
  }
}

customElements.define("t-header", THeader);

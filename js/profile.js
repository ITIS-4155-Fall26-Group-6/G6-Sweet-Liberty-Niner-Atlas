        document.addEventListener("DOMContentLoaded", async () => {
            const token = localStorage.getItem("authToken");
            const photo = document.getElementById("profile-photo");
            const initial = document.getElementById("profile-initial");
            const removePhotoButton = document.getElementById("remove-profile-photo");
            const photoMessage = document.getElementById("profile-photo-message");
            const loading = document.getElementById("profile-loading");
            const details = document.getElementById("profile-details");
            const errorMessage = document.getElementById("profile-error");
            let photoStorageKey = "";

            if (!token) {
                window.location.href = "login.html";
                return;
            }

            const showPhoto = (username) => {
                photo.removeAttribute("src");
                photo.alt = "";
                photo.hidden = true;
                initial.textContent = username.charAt(0).toUpperCase() || "?";
                initial.hidden = false;
            };

            try {
                const response = await fetch(`${API_BASE_URL}/profile/me`, {
                    method: "GET",
                    headers: getAuthHeaders()
                });

                if (!response.ok) {
                    if (response.status === 401 || response.status === 403) {
                        localStorage.removeItem("authToken");
                        window.location.href = "login.html";
                        return;
                    }

                    throw new Error(`Profile request failed: ${response.status}`);
                }

                const user = await response.json();
                document.getElementById("username").textContent = user.username;
                document.getElementById("email").textContent = user.email;
                showPhoto(user.username);
                loading.hidden = true;
                details.hidden = false;
            } catch (error) {
                console.error("Failed to load profile:", error);
                loading.hidden = true;
                errorMessage.hidden = false;
            }

            document.getElementById("profile-signout").addEventListener("click", () => {
                localStorage.removeItem("authToken");
                window.location.href = "index.html";
            });
        });
        // CSV download button
        document.addEventListener("DOMContentLoaded", () => {
            const csvButton = document.getElementById("downloadCsvBtn");
            const csvStatus = document.getElementById("csvStatus");

            csvButton.addEventListener("click", async () => {
                csvButton.disabled = true;
                csvStatus.textContent = "Preparing your CSV...";

                try {
                    const token = localStorage.getItem("authToken");

                    const response = await fetch("http://127.0.0.1:8000/calendar/export", {
                        headers: { "Authorization": `Bearer ${token}` }
                    });

                    if (!response.ok) {
                        throw new Error("Server responded with " + response.status);
                    }

                    const blob = await response.blob();
                    const url = URL.createObjectURL(blob);

                    const link = document.createElement("a");
                    link.href = url;
                    link.download = "Calendar.csv";
                    document.body.appendChild(link);
                    link.click();
                    link.remove();

                    URL.revokeObjectURL(url);
                    csvStatus.textContent = "Download started.";
                } catch (error) {
                    csvStatus.textContent = "Download failed: " + error.message;
                } finally {
                    csvButton.disabled = false;
                }
            });
        });   

(() => {
  const resourceGrid = document.getElementById("resource-grid");
  const filterButtons = Array.from(document.querySelectorAll(".filter-button"));
  const searchInput = document.getElementById("searchbar");
  const favoriteCount = document.getElementById("favorite-count");
  const emptyState = document.getElementById("empty-state");
  const emptyStateTitle = document.getElementById("empty-state-title");
  const emptyStateMessage = document.getElementById("empty-state-message");
  const clearFiltersButton = document.getElementById("clear-filters");

  let activeFilter = "all";
  let favorites = new Set();

  const cards = Array.from(resourceGrid.querySelectorAll(".resource-card"));

  // Read saved favorites from localStorage
  async function readStoredFavorites() {
    try {
      const resources = await API.getFavoriteResources();

      if (!Array.isArray(resources)) {
        throw new Error("Invalid favorites response");
      }

      return resources.map((resource) => resource.name);
    } catch (error) {
      console.log("Failed to read user favorited resources:", error);
      return [];
    }
  }

  async function loadFavorites() {
    const storedFavorites = await readStoredFavorites();

    const validIds = new Set(cards.map((card) => card.dataset.resourceId));
    favorites = new Set(storedFavorites.filter((id) => validIds.has(id)));
    // console.log(favorites);
  }

  // Update favorite buttons and counter
  function updateFavoriteControls() {
    cards.forEach((card) => {
      const button = card.querySelector(".favorite-button");

      if (!button) return;

      const id = card.dataset.resourceId;
      const name = card.querySelector("h3")?.textContent.trim() || "Resource";

      const isFavorite = favorites.has(id);

      button.setAttribute("aria-pressed", String(isFavorite));

      button.setAttribute(
        "aria-label",
        `${isFavorite ? "Remove" : "Add"} ${name} ${
          isFavorite ? "from" : "to"
        } favorites`,
      );
    });

    if (favoriteCount) {
      favoriteCount.textContent = favorites.size;
    }
  }

  // Search and filter resource cards
  function applyFilters() {
    const query = searchInput.value.trim().toLowerCase();

    let visibleCount = 0;

    cards.forEach((card) => {
      const id = card.dataset.resourceId;
      const category = card.dataset.category;

      const searchableText = [
        card.dataset.search || "",
        card.querySelector("h3")?.textContent || "",
        card.querySelector(".resource-card__description")?.textContent || "",
        card.querySelector(".resource-card__category")?.textContent || "",
      ]
        .join(" ")
        .toLowerCase();

      const matchesSearch = !query || searchableText.includes(query);

      const matchesCategory =
        activeFilter === "all" ||
        (activeFilter === "favorites" && favorites.has(id)) ||
        category === activeFilter;

      const isVisible = matchesSearch && matchesCategory;

      card.hidden = !isVisible;

      if (isVisible) {
        visibleCount++;
      }
    });

    // Show or hide empty state
    if (emptyState) {
      emptyState.hidden = visibleCount !== 0;
    }

    const noFavorites =
      activeFilter === "favorites" && favorites.size === 0 && !query;

    if (emptyStateTitle) {
      emptyStateTitle.textContent = noFavorites
        ? "No favorites yet"
        : "No resources found";
    }

    if (emptyStateMessage) {
      emptyStateMessage.textContent = noFavorites
        ? "Select the heart on any resource to keep it close at hand."
        : "Try another search or clear your filters to see all resources.";
    }
  }

  // Change the active category
  function setActiveFilter(filter) {
    activeFilter = filter;

    filterButtons.forEach((button) => {
      const isActive = button.dataset.filter === filter;

      button.setAttribute("aria-pressed", String(isActive));
    });

    applyFilters();
  }

  // Category button listeners
  filterButtons.forEach((button) => {
    button.addEventListener("click", () => {
      setActiveFilter(button.dataset.filter);
    });
  });

  // Handle favorite button clicks
  resourceGrid.addEventListener("click", async (event) => {
    const favoriteButton = event.target.closest(".favorite-button");

    if (!favoriteButton || favoriteButton.disabled) return;

    const card = favoriteButton.closest(".resource-card");
    if (!card) return;

    const id = card.dataset.resourceId;
    const resource = { name: id };
    const wasFavorite = favorites.has(id);

    if (wasFavorite) {
      favorites.delete(id);
    } else {
      favorites.add(id);
    }

    updateFavoriteControls();
    applyFilters();
    favoriteButton.disabled = true;

    try {
      if (wasFavorite) {
        await API.deleteFavoriteResource(resource);
      } else {
        await API.addFavoriteResource(resource);
      }
    } catch (error) {
      console.error("Failed to update favorite:", error);

      if (wasFavorite) {
        favorites.add(id);
      } else {
        favorites.delete(id);
      }

      updateFavoriteControls();
      applyFilters();
    } finally {
      favoriteButton.disabled = false;
    }
  });

  // Live search
  searchInput.addEventListener("input", applyFilters);

  // Clear search and filters
  if (clearFiltersButton) {
    clearFiltersButton.addEventListener("click", () => {
      searchInput.value = "";

      setActiveFilter("all");

      searchInput.focus();
    });
  }

  // Initialize page
  loadFavorites()
    .then(() => {
      updateFavoriteControls();
      applyFilters();
    })
    .catch((error) => {
      console.error("Failed to load user favorites:", error);
    });
})();

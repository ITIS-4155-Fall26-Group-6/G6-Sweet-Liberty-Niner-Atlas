// const API_BASE_URL = "http://127.0.0.1:8000";
const HIDDEN_EVENTS_STORAGE_KEY = "niner-atlas-hidden-events";

let loadedEvents = [];

function getEventTypes(event) {
    return event.event_type ? [event.event_type] : [];
}

function getEventTime(event) {
    if (!event) return null; 
    const startTime = event.start_time || event.start_date;
    const endTime = event.end_time;

    if (!startTime) return null;

    const formattedStart = startTime.slice(0, 16);
    const formattedEnd = endTime ? endTime.slice(0, 16) : null;
    return [formattedStart, formattedEnd];
}

function getExperienceLabel(experience) {
    const labels = {
        inperson: "In person",
        virtual: "Virtual",
        hybrid: "Hybrid"
    };

    return labels[experience] || experience || "Experience not specified";
}

function isReminderOnlyEvent(event) {
    const title = event.title || "";
    const location = event.location || "";
    const eventTypes = event.event_type || "";
    const isAcademicCalendar =
        location.toLowerCase().includes("academic calendar") ||
        eventTypes.toLowerCase() === "academic calendar";
    const reminderTitle = /\b(schedule of classes|registration appointment times?).*available on (?:the )?web\b/i;

    return isAcademicCalendar && reminderTitle.test(title);
}

function matchesSelectedFilters(event) {
    const experience = document.getElementById("experience-filter").value;
    const eventType = document.getElementById("event-type-filter").value;
    const matchesExperience = !experience || event.experience === experience;
    const matchesType = !eventType || getEventTypes(event).includes(eventType);

    return matchesExperience && matchesType;
}

function populateFilters(events) {
    const eventsArray = Object.values(events);
    const experienceFilter = document.getElementById("experience-filter");
    const eventTypeFilter = document.getElementById("event-type-filter");
    const experiences = [...new Set(eventsArray.map((event) => event.experience).filter(Boolean))]
        .sort((a, b) => getExperienceLabel(a).localeCompare(getExperienceLabel(b)));
    const eventTypes = [...new Set(eventsArray.flatMap(getEventTypes))]
        .sort((a, b) => a.localeCompare(b));

    experiences.forEach((experience) => {
        const option = document.createElement("option");
        option.value = experience;
        option.textContent = getExperienceLabel(experience);
        experienceFilter.appendChild(option);
    });

    eventTypes.forEach((eventType) => {
        const option = document.createElement("option");
        option.value = eventType;
        option.textContent = eventType;
        eventTypeFilter.appendChild(option);
    });
}

function createLocationIcon() {
    const svgNamespace = "http://www.w3.org/2000/svg";
    const icon = document.createElementNS(svgNamespace, "svg");
    const pin = document.createElementNS(svgNamespace, "path");
    const dot = document.createElementNS(svgNamespace, "circle");

    icon.setAttribute("viewBox", "0 0 24 24");
    icon.setAttribute("fill", "none");
    icon.setAttribute("stroke", "currentColor");
    icon.setAttribute("stroke-width", "1.8");
    icon.setAttribute("stroke-linecap", "round");
    icon.setAttribute("stroke-linejoin", "round");
    icon.setAttribute("aria-hidden", "true");
    pin.setAttribute("d", "M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z");
    dot.setAttribute("cx", "12");
    dot.setAttribute("cy", "10");
    dot.setAttribute("r", "2.5");
    icon.append(pin, dot);

    return icon;
}

function formatEventDate(value) {
    if (!value) return "Date to be announced";

    const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(value);
    const date = new Date(dateOnly ? `${value}T00:00:00` : value);

    if (Number.isNaN(date.getTime())) return value;

    return new Intl.DateTimeFormat(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric"
    }).format(date);
}

function getEventKey(event) {
    return String(
        event.event_id ||
        event.page_url ||
        `${event.title || "untitled"}|${event.start_date || "no-date"}|${event.location || "no-location"}`
    );
}

function getHiddenEventKeys() {
    try {
        const storedKeys = JSON.parse(localStorage.getItem(HIDDEN_EVENTS_STORAGE_KEY) || "[]");
        return new Set(Array.isArray(storedKeys) ? storedKeys : []);
    } catch (error) {
        return new Set();
    }
}

function saveHiddenEventKeys(keys) {
    try {
        localStorage.setItem(HIDDEN_EVENTS_STORAGE_KEY, JSON.stringify([...keys]));
    } catch (error) {
        console.warn("Hidden event preferences could not be saved.", error);
    }
}

function createEventCard(event, onHide) {
    const card = document.createElement("article");
    const date = document.createElement("p");
    const body = document.createElement("div");
    const title = document.createElement("h3");
    const meta = document.createElement("p");
    const location = document.createElement("p");
    const locationText = document.createElement("span");
    const actions = document.createElement("div");
    const link = document.createElement("a");
    const hideButton = document.createElement("button");
    const addToCalendar = document.createElement("button");
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    const description = document.createElement("p");

    card.className = "event-card";
    date.className = "event-card__date";
    body.className = "event-card__body";
    title.className = "event-card__title";
    meta.className = "event-card__meta";
    location.className = "event-card__location";
    actions.className = "event-card__actions";
    link.className = "event-card__link";
    hideButton.className = "event-card__hide";
    addToCalendar.className = "event-card__add";
    details.className = "event-card__details";
    summary.className = "event-card__summary";
    description.className = "event-card__description";

    date.textContent = formatEventDate(event.start_date);
    title.textContent = event.title || "Untitled Event";
    const eventTypes = getEventTypes(event);

    meta.textContent = eventTypes.length
    ? `${getExperienceLabel(event.experience)} • ${eventTypes.join(", ")}`
    : getExperienceLabel(event.experience);
    locationText.textContent = event.location || "Location to be announced";

    link.textContent = "View Event";
    link.href = event.page_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.setAttribute("aria-label", `View ${title.textContent} event details (opens in a new tab)`);

    //Date Fetch
    a = getEventTime(event);
    addToCalendar.dataset.startTime = a[0];
    addToCalendar.dataset.endTime = a[1];

    addToCalendar.type = "button";
    addToCalendar.textContent = "Add Event to Calendar";
    addToCalendar.addEventListener("click", (e) => {
    //    const placeholderDate = Temporal.Now.plainDateTimeISO().toString(); 
       const dateValue = e.currentTarget.dataset.startTime;
       const dateValue2 = e.currentTarget.dataset.endTime;
       const cleanedEndTime = (dateValue2 !== "null" && dateValue2.trim() !== "") ? dateValue2 : null;
    //    console.log(dateValue);
    //    console.log(dateValue2);
    //    console.log(cleanedEndTime)

       const event = {
            name: title.textContent,
            start_time: dateValue,
            end_time: cleanedEndTime,
            place: location.textContent,
            info: description.textContent || "No description",
            type: 'Event',
        };
        API.createEvent(event);
        // alert("Event Added to Your Calendar")
    });

    hideButton.type = "button";
    hideButton.textContent = "Hide";
    hideButton.setAttribute("aria-label", `Hide ${title.textContent}`);
    hideButton.addEventListener("click", () => {
        card.classList.add("is-hiding");
        hideButton.disabled = true;
        window.setTimeout(() => onHide(event), 180);
    });

    summary.textContent = "View description";
    description.textContent = event.description || "No description provided.";
    details.addEventListener("toggle", () => {
        summary.firstChild.textContent = details.open ? "Hide description" : "View description";
    });

    body.append(title, meta);
    location.append(createLocationIcon(), locationText);
    actions.append(addToCalendar, link, hideButton);
    details.append(summary, description);
    card.append(date, body, location, actions, details);

    return card;
}

function renderEvents() {
    const loadingScreen = document.getElementById("loading");
    const container = document.getElementById("events-container");
    const eventsCount = document.getElementById("events-count");
    const showHiddenButton = document.getElementById("show-hidden-events");
    const clearFiltersButton = document.getElementById("clear-event-filters");
    const hiddenKeys = getHiddenEventKeys();
    const unhiddenEvents = loadedEvents.filter((event) => !hiddenKeys.has(getEventKey(event)));
    const visibleEvents = unhiddenEvents.filter(matchesSelectedFilters);
    const hiddenCount = loadedEvents.length - unhiddenEvents.length;
    const filtersActive =
        document.getElementById("experience-filter").value !== "" ||
        document.getElementById("event-type-filter").value !== "";

    container.replaceChildren();
    loadingScreen.hidden = true;
    loadingScreen.classList.remove("events-state--error");
    eventsCount.textContent = filtersActive
        ? `${visibleEvents.length} of ${unhiddenEvents.length} events`
        : `${visibleEvents.length} ${visibleEvents.length === 1 ? "event" : "events"}`;
    showHiddenButton.hidden = hiddenCount === 0;
    showHiddenButton.textContent = `Show hidden (${hiddenCount})`;
    clearFiltersButton.hidden = !filtersActive;

    if (visibleEvents.length === 0) {
        loadingScreen.hidden = false;
        const message = document.createElement("p");
        if (loadedEvents.length === 0) {
            message.textContent = "No upcoming events are available right now.";
        } else if (unhiddenEvents.length === 0) {
            message.textContent = "All events are hidden. Use Show hidden to restore them.";
        } else {
            message.textContent = "No events match the selected filters.";
        }
        loadingScreen.replaceChildren(message);
        return;
    }

    const cards = document.createDocumentFragment();
    visibleEvents.forEach((event) => {
        cards.appendChild(createEventCard(event, (eventToHide) => {
            const updatedHiddenKeys = getHiddenEventKeys();
            updatedHiddenKeys.add(getEventKey(eventToHide));
            saveHiddenEventKeys(updatedHiddenKeys);
            renderEvents();
        }));
    });
    container.appendChild(cards);
}

async function loadEvents() {
    const loadingScreen = document.getElementById("loading");
    const eventsCount = document.getElementById("events-count");

    try {
        const response = await fetch(`${API_BASE_URL}/api/events`);
        if (!response.ok) throw new Error(`HTTP error: ${response.status}`);

        const data = await response.json();
        loadedEvents = Object.values(data.events || {});
        loadedEvents = loadedEvents.filter((event) => !isReminderOnlyEvent(event));
        populateFilters(loadedEvents);
        renderEvents();
    } catch (error) {
        console.error("Failed to load events:", error);
        loadingScreen.hidden = false;
        loadingScreen.classList.add("events-state--error");
        loadingScreen.innerHTML = "<p>Events could not be loaded. Please try again later.</p>";
        eventsCount.textContent = "Unavailable";
    }
}

document.getElementById("show-hidden-events").addEventListener("click", () => {
    saveHiddenEventKeys(new Set());
    renderEvents();
});

document.getElementById("experience-filter").addEventListener("change", renderEvents);
document.getElementById("event-type-filter").addEventListener("change", renderEvents);
document.getElementById("clear-event-filters").addEventListener("click", () => {
    document.getElementById("experience-filter").value = "";
    document.getElementById("event-type-filter").value = "";
    renderEvents();
});

loadEvents();

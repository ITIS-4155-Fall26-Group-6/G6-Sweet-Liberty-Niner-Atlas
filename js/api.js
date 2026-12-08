// Base URL for the FastAPI backend. Change this one line when the API
// moves (e.g. from local uvicorn to a deployed URL) — every page that
// loads this file picks up the change automatically.

// TODO: improve error handling
//       update models so that user can enter a start and end time
//       add update, delete operations for calendar
//       add refresh token so user does not have to re login

const API_BASE_URL = "http://127.0.0.1:8000";

function getAuthHeaders() {
  const token = localStorage.getItem("authToken");

  return {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

const API = {
  async getFavoriteResources() {
    const response = await fetch(`${API_BASE_URL}/resources`, {
      method: "GET",
      headers: getAuthHeaders(),
    });

    if (!response.ok) {
      throw new Error(
        `Failed to fetch favorite resources: ${response.statusText}`,
      );
    }

    // const k = await response.json();

    return await response.json();
  },

  async addFavoriteResource(resourceData) {
    const response = await fetch(`${API_BASE_URL}/resources`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(resourceData),
    });

    console.log(JSON.stringify(resourceData));

    if (!response.ok) {
      throw new Error(
        `Failed to add favorite resource: ${response.statusText}`,
      );

      // const errorData = await response.json();

      // console.error("FastAPI validation error:", errorData);

      // throw new Error(
      //   `Failed to add favorite resource: ${JSON.stringify(errorData.detail)}`,
      // );
    }

    return await response.json();
  },

  async deleteFavoriteResource(resourceData) {
    const response = await fetch(
      `${API_BASE_URL}/resources/${resourceData.name}`,
      {
        method: "DELETE",
        headers: getAuthHeaders(),
      },
    );

    if (!response.ok) {
      throw new Error(
        `Failed to delete favorite resource: ${response.statusText}`,
      );
    }

    return await response.json();
  },

  async fetchEvents() {
    const response = await fetch(`${API_BASE_URL}/calendar`, {
      method: "GET",
      headers: getAuthHeaders(),
    });

    //make bette error handling
    if (!response.ok) {
      throw new Error(
        `Failed to fecth calendar events: ${response.statusText}`,
      );
    }

    const rawEvents = await response.json();

    const formattedEvents = rawEvents.map((item) => ({
      id: item.id,
      title: item.name,
      start: item.start_time,
      end: item.end_time,
      extendedProps: {
        place: item.place,
        lat: item.latitude,
        long: item.longitude,
        info: item.info,
        type: item.type,
      },
    }));

    return formattedEvents;
  },

  async importCanvasCalendar(url) {
    // The browser sends its IANA timezone so backend-stored local datetimes
    // match the timezone used to display events in FullCalendar.
    const response = await fetch(`${API_BASE_URL}/calendar/import`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify({
        url,
        client_timezone:
          Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
      }),
    });

    const result = await response.json();
    if (!response.ok) {
      throw new Error(
        result.detail || `Failed to import calendar: ${response.statusText}`,
      );
    }
    return result;
  },

  async getSyncedCanvasFeeds() {
    const response = await fetch(`${API_BASE_URL}/calendar/feeds`, {
      method: "GET",
      headers: getAuthHeaders(),
    });

    if (!response.ok) {
      throw new Error(
        `Failed to check synced Canvas feeds: ${response.statusText}`,
      );
    }
    return await response.json();
  },

  async reloadCanvasFeeds() {
    const response = await fetch(`${API_BASE_URL}/calendar/feeds/reload`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify({
        client_timezone:
          Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
      }),
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(
        result.detail ||
          `Failed to reload Canvas feeds: ${response.statusText}`,
      );
    }
    return result;
  },

  async unsyncCanvasFeeds() {
    const response = await fetch(`${API_BASE_URL}/calendar/feeds`, {
      method: "DELETE",
      headers: getAuthHeaders(),
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(
        result.detail ||
          `Failed to unsync Canvas feeds: ${response.statusText}`,
      );
    }
    return result;
  },

  async createEvent(eventData) {
    const response = await fetch(`${API_BASE_URL}/calendar`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(eventData),
    });

    // console.log(JSON.stringify(eventData));

    if (!response.ok) {
      throw new Error(
        `Failed to create calendar events: ${response.statusText}`,
      );
    }

    return await response.json();
  },

  async updateEvent(eventId, updatedData) {
    const response = await fetch(`${API_BASE_URL}/calendar/${eventId}`, {
      method: "PUT",
      headers: getAuthHeaders(),
      body: JSON.stringify(updatedData),
    });

    if (!response.ok) {
      throw new Error(
        `Failed to update calendar event: ${response.statusText}`,
      );
    }

    const item = await response.json();

    console.log(item);

    const formattedUpdatedEvent = {
      id: item.id,
      title: item.name,
      start: item.start_time,
      end: item.end_time,
      extendedProps: {
        place: item.place,
        lat: item.latitude,
        long: item.longitude,
        info: item.info,
        type: item.type,
      },
    };

    return formattedUpdatedEvent;
  },

  async deleteEvent(eventId) {
    const response = await fetch(`${API_BASE_URL}/calendar/${eventId}`, {
      method: "DELETE",
      headers: getAuthHeaders(),
    });

    if (!response.ok) {
      throw new Error(
        `Failed to delete calendar event: ${response.statusText}`,
      );
    }

    return await response.json();
  },
};

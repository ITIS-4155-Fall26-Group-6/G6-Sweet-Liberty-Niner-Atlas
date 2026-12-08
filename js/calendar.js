// TODO -fix var names for better readability
//      -maybe separate functions / improve logic for better readability

//Formatter to fix time shift when ediiting
function formatForDateTimeLocal(dateInput) {
  if (!dateInput) return "";
  const d = new Date(dateInput);

  const pad = (num) => String(num).padStart(2, "0");

  const year = d.getFullYear();
  const month = pad(d.getMonth() + 1);
  const day = pad(d.getDate());
  const hours = pad(d.getHours());
  const minutes = pad(d.getMinutes());

  return `${year}-${month}-${day}T${hours}:${minutes}`;
}

//For display time in 12 hr format
//Use only for read-only
function formatLocal12Hour(dateInput) {
  if (!dateInput) return "";
  const d = new Date(dateInput);
  const pad = (num) => String(num).padStart(2, "0");

  const year = d.getFullYear();
  const month = pad(d.getMonth() + 1);
  const day = pad(d.getDate());

  let hours = d.getHours();
  const ampm = hours >= 12 ? "PM" : "AM";
  hours = hours % 12;
  hours = hours ? hours : 12;

  const minutes = pad(d.getMinutes());

  return `${month}/${day}/${year} ${hours}:${minutes} ${ampm}`;
}

document.addEventListener("DOMContentLoaded", function () {
  console.count("CALENDAR PAGE INITIALIZED");
  console.trace("Calendar initialization source");
  const calendarDIV = document.getElementById("calendar");

  const eventCreationModal = document.getElementById("myModal");
  const eventForm = document.getElementById("eventForm");
  const cancelFormBtn = document.getElementById("cancelForm");
  const formTitle = document.getElementById("formTitle");
  const importCalendarModal = document.getElementById("importCalendarModal");
  const importCalendarForm = document.getElementById("importCalendarForm");
  const importCalendarStatus = document.getElementById("importCalendarStatus");
  const cancelCalendarImport = document.getElementById("cancelCalendarImport");
  const unsyncCalendarFeeds = document.getElementById("unsyncCalendarFeeds");

  const selectedEventInfo = document.getElementById("eventModal");
  const eventTitle = document.getElementById("eventTitle");
  const eventStart = document.getElementById("eventStart");
  const eventEnd = document.getElementById("eventEnd");
  const eventPlace = document.getElementById("eventPlace");
  const eventDesc = document.getElementById("eventInfo");
  const eventType = document.getElementById("eventType");
  const deleteEventBtn = document.getElementById("deleteEvent");
  const closeSelectedEventBtn = document.getElementById("closeWindow");
  const editEventBtn = document.getElementById("editEvent");
  let eventID = null;
  let selectedEvent = null;

  const calendar = new FullCalendar.Calendar(calendarDIV, {
    initialView: "dayGridMonth",
    headerToolbar: {
      left: "prev,next today",
      center: "title",
      right: "dayGridMonth,timeGridWeek,timeGridDay addEventButton importCalendarButton",
    },

    // fix so that unselect it prompts event creation / autofills date
    // selectable: true,
    // select: function() {
    //     eventCreationModal.showModal();
    // },

    events: async function (info, successCallback, failureCallback) {
      console.count("FULLCALENDAR FETCH TRIGGERED");
      try {
        const events = await API.fetchEvents();
        successCallback(events);
      } catch (error) {
        console.error("Fetch Failed:", error);
        failureCallback(error);
      }
    },

    eventClick: function (info) {
      eventID = info.event.id;
      selectedEvent = info.event;

      eventTitle.textContent = `${info.event.title}`;
      eventStart.textContent = `${formatLocal12Hour(info.event.start)}`;
      eventEnd.textContent = `${formatLocal12Hour(info.event.end)}`;
      eventPlace.textContent = `${info.event.extendedProps.place}`;
      eventDesc.textContent = `${info.event.extendedProps.info}`;
      eventType.textContent = `${info.event.extendedProps.type}`;

      selectedEventInfo.showModal();
    },

    customButtons: {
      addEventButton: {
        text: "Create Event",
        click: function () {
          // console.log('oh yea');
          formTitle.textContent = "Create Event";
          eventCreationModal.showModal();
        },
      },
      importCalendarButton: {
        text: "Import Canvas Calendar",
        click: function () {
          importCalendarModal.showModal();
        },
      },
    },
  });

  calendar.render();

  // Selected Event Window
  closeSelectedEventBtn.addEventListener("click", () => {
    selectedEventInfo.close();
  });

  deleteEventBtn.addEventListener("click", async function (eventId) {
    await API.deleteEvent(eventID);
    calendar.refetchEvents();
    selectedEventInfo.close();
  });

  editEventBtn.addEventListener("click", () => {
    formTitle.textContent = "Update Event";
    selectedEventInfo.close();

    //Repopulates Form
    eventForm.elements["name"].value = selectedEvent.title;
    if (selectedEvent.start) {
      eventForm.elements["start"].value = formatForDateTimeLocal(
        selectedEvent.start,
      );
    }
    if (selectedEvent.end) {
      eventForm.elements["end"].value = formatForDateTimeLocal(
        selectedEvent.end,
      );
    }
    eventForm.elements["place"].value = selectedEvent.extendedProps.place;
    eventForm.elements["info"].value = selectedEvent.extendedProps.info;
    eventForm.elements["type"].value = selectedEvent.extendedProps.type;

    eventCreationModal.showModal();
  });

  // Event Creation/Update Form
  cancelFormBtn.addEventListener("click", () => {
    eventForm.reset();
    eventCreationModal.close();
  });

  cancelCalendarImport.addEventListener("click", () => {
    importCalendarForm.reset();
    importCalendarModal.close();
  });

  unsyncCalendarFeeds.addEventListener("click", async () => {
    try {
      const result = await API.unsyncCanvasFeeds();
      importCalendarStatus.textContent =
        `Unsynced ${result.unsynced} Canvas feed(s) and removed ${result.deleted_events} imported event(s).`;
      calendar.refetchEvents();
    } catch (error) {
      importCalendarStatus.textContent = error.message;
    }
  });

  importCalendarForm.addEventListener("submit", async function (event) {
    event.preventDefault();
    const url = new FormData(importCalendarForm).get("url").trim();
    // Show API errors in the dialog; they are otherwise easy to miss because
    // the calendar's existing source reports load failures separately.
    importCalendarStatus.textContent = "Importing calendar...";

    try {
      const result = await API.importCanvasCalendar(url);
      importCalendarStatus.textContent =
        `Imported ${result.imported} events; skipped ${result.skipped} duplicates. Feed saved for automatic reload.`;
      calendar.refetchEvents();
    } catch (error) {
      importCalendarStatus.textContent = error.message;
      console.count("CANVAS FEED RELOAD CHECK");
    }
  });

  async function reloadSyncedCanvasFeeds() {
    try {
      const syncedFeeds = await API.getSyncedCanvasFeeds();
      if (syncedFeeds.count > 0) {
        importCalendarStatus.textContent = "Reloading synced Canvas feeds...";
        const result = await API.reloadCanvasFeeds();
        calendar.refetchEvents();
        importCalendarStatus.textContent = result.failures.length
          ? `Reloaded feeds with ${result.imported} new event(s); ${result.failures.length} feed(s) failed: ${result.failures.map((failure) => failure.detail).join(" ")}`
          : `Reloaded ${result.feeds} Canvas feed(s); added ${result.imported} new event(s).`;
      }
    } catch (error) {
      importCalendarStatus.textContent = `Could not reload synced Canvas feeds: ${error.message}`;
      console.error("Canvas feed reload failed:", error);
    }
  }

  reloadSyncedCanvasFeeds();

  eventForm.addEventListener("submit", async function (e) {
    e.preventDefault();
    // console.log("yoooooooooo")

    const formData = new FormData(eventForm);
    const rawData = Object.fromEntries(formData.entries());

    // console.log(rawData);

    const eventData = {
      name: rawData.name?.trim(),
      start_time: rawData.start,
      end_time: rawData.end || rawData.start,
      place: rawData.place?.trim() || "None",
      info: rawData.info?.trim() || "No description provided",
      type: rawData.type || "Event",
    };

    // console.log(eventData);
    try {
      if (eventID) {
        await API.updateEvent(eventID, eventData);
      } else {
        await API.createEvent(eventData);
      }

      eventID = null;
      eventForm.reset();
      calendar.refetchEvents();
      eventCreationModal.close();
    } catch (error) {
      console.error("Operation failed", error);
    }
  });
});

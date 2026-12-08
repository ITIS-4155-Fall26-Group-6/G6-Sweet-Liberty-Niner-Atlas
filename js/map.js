var markersLayer = L.layerGroup();
var map = L.map("map", {
  // maxZoom: 18,
  // minZoom: 10,
}).setView([35.3064, -80.7341], 15);
window.addEventListener("resize", () => {
  map.invalidateSize();
});

var oms = new OverlappingMarkerSpiderfier(map, {
  keepSpiderfied: true,
  legWeight: 6.0,
});
oms.legColors.usual = "#046A38";
oms.legColors.highlighted = "#A49665";

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution:
    '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(map);

//Reset View
L.control
  .resetView({
    position: "topleft",
    title: "Reset view",
    latlng: L.latLng([35.3064, -80.7341]),
    zoom: 15,
  })
  .addTo(map);

let route = null;

// Gives directions to event based on user's current location
function startRoute(destLat, destLong) {
  if (route) {
    map.removeControl(route);
    route = null;
  }

  const loader = document.getElementById("map-loader");
  if (loader) loader.style.display = "block";

  map.locate();
  map.closePopup();

  map.once("locationfound", function (e) {
    // console.log(e.latlng)
    if (loader) loader.style.display = "none";

    route = L.Routing.control({
      waypoints: [L.latLng(e.latlng), L.latLng(destLat, destLong)],
      lineOptions: {
        styles: [{ color: "#00703c", weight: 5, opacity: 0.8 }],
      },
      draggableWaypoints: false,
      addWaypoints: false,
      collapsible: true,
    }).addTo(map);
  });

  map.once("locationerror", function (e) {
    if (loader) loader.style.display = "none";
    alert(e.message);
  });
}

//Gets users cal events and (title, location)
async function getEvents() {
  try {
    markersLayer.clearLayers();
    const sidebarList = document.getElementById("sidebar-events");
    sidebarList.innerHTML = "";
    const unfilteredEvents = await API.fetchEvents();
    const filteredEvents = [];

    for (let i = 0; i < unfilteredEvents.length; i++) {
      const event = unfilteredEvents[i];
      const place = event.extendedProps?.place;
      const lat = event.extendedProps?.lat;
      const long = event.extendedProps?.long;

      console.log(event);

      if (lat != null && long != null && place !== "None") {
        filteredEvents.push([
          unfilteredEvents[i].title,
          unfilteredEvents[i].start,
          unfilteredEvents[i].extendedProps.place,
          unfilteredEvents[i].extendedProps.lat,
          unfilteredEvents[i].extendedProps.long,
        ]);
      }
    }
    // console.log(filteredEvents);

    //User has no mappable events
    if (filteredEvents.length === 0) {
      const card = document.createElement("div");
      card.className = "event-card";
      card.innerHTML =
        `<h4>No Mappable Events</h4>` +
        `<p>Try adding an event with a location to your calendar!</p>`;
      sidebarList.appendChild(card);
    }

    for (let i = 0; i < filteredEvents.length; i++) {
      // console.log(filteredEvents[i]);
      // Making event markers for map
      const lat = filteredEvents[i][3];
      const long = filteredEvents[i][4];
      const formattedTime = new Date(filteredEvents[i][1]).toLocaleDateString();
      const markerInfo = document.createElement("div");
      markerInfo.className = "marker-info";
      markerInfo.innerHTML =
        `<h1>${filteredEvents[i][0]}</h1>` +
        `<p>Date: ${formattedTime}</p>` +
        `<p>Location: ${filteredEvents[i][2]} </p>` +
        `<button type="button" onclick="startRoute(${lat}, ${long})">Get Directions!</button>`;

      let marker = L.marker([lat, long]).addTo(map);
      marker.bindPopup(markerInfo);
      markersLayer.addLayer(marker);
      oms.addMarker(marker);
      // console.log(filteredEvents[i])

      // Making sidebar cards
      const card = document.createElement("div");
      card.className = "event-card";
      card.innerHTML =
        `<h4>${filteredEvents[i][0]}</h4>` +
        `<p>Date: ${formattedTime} </p>` +
        `<p>Location: ${filteredEvents[i][2]} </p>` +
        `<button type="button" onclick="startRoute(${lat}, ${long})">Get Directions!</button>`;

      //Zoom to map event
      card.addEventListener("click", () => {
        map.flyTo([lat, long], 17, {
          animate: true,
          duration: 1.0,
        });
        marker.openPopup();
      });
      sidebarList.appendChild(card);
    }
  } catch (e) {
    console.error("Failed to load map events:", e);
  }
}

getEvents();

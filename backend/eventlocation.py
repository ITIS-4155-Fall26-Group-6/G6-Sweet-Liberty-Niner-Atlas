from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
import json
from thefuzz import fuzz

geolocator = Nominatim(user_agent="NinerAtlas (atlas@gmail.com)")
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1.0)

with open("buildings.json", "r") as file:
    data = json.load(file)

# Finds best match in buildings database and falls back on Nominatim for off campus events and unfamilar searches
def getCoordinates(address):
    if not address:
        return None, None

    address = address.strip().casefold()

    excludedVals = ["zoom", "virtual", "online", "location to be announced"]
    if any(exc in address for exc in excludedVals) or len(address) <= 2:
        return None, None

    fields = [
        "BUILDING_NAME", "ALTNAME" , "BUILDING_NAME_ABBREV_BANNER", "BUILDING_NAME_ABBREV_R25"
    ]

    bestMatch = None
    highestScore = 0

    for building in data:
        for field in fields:
            # if field val is null
            if not building.get(field):
                continue

            score = fuzz.partial_ratio(address, str(building.get(field)).strip().casefold())
            # print(score)
            if score >= 90 and score > highestScore:
                highestScore = score
                bestMatch = building

    if bestMatch:
        lat = bestMatch.get("LATITUDE")
        long = bestMatch.get("LONGITUDE")
        if lat == None:
            lat = bestMatch.get("LATITUDE_CUSTOM")
        if long == None:
            long = bestMatch.get("LONGITUDE_CUSTOM")

        if lat is not None and long is not None:
            return lat, long

    try:
        location = geocode(address)
        if location:
            return location.latitude, location.longitude
        else:
            return None, None
    except Exception as e:
        print(f"Failed to find event location: {e}")
    return None, None
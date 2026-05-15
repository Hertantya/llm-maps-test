import os
import httpx
from dotenv import load_dotenv

load_dotenv()

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

if not GOOGLE_MAPS_API_KEY:
    raise RuntimeError(
        "GOOGLE_MAPS_API_KEY is not set. "
        "Please add it to your .env file."
    )

PLACES_TEXT_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"
PLACE_DETAILS_URL      = "https://maps.googleapis.com/maps/api/place/details/json"
GEOCODE_URL            = "https://maps.googleapis.com/maps/api/geocode/json"


async def search_places(query: str, location_bias: str = "") -> dict:

    full_query = f"{query} {location_bias}".strip()
    params = {
        "query"  : full_query,
        "key"    : GOOGLE_MAPS_API_KEY,
        "fields" : "name,formatted_address,rating,place_id,geometry",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(PLACES_TEXT_SEARCH_URL, params=params)
            response.raise_for_status()  
            data = response.json()
        except httpx.HTTPStatusError as e:
            return {"places": [], "map_html": "", "error": f"HTTP error: {e}"}
        except httpx.RequestError as e:
            return {"places": [], "map_html": "", "error": f"Network error: {e}"}

    if data.get("status") != "OK":
        return {
            "places"   : [],
            "map_html" : "",
            "error"    : f"Google Maps error: {data.get('status')} — {data.get('error_message', '')}",
        }

    places = []
    for result in data.get("results", [])[:5]: 
        place_id = result.get("place_id", "")
        place = {
            "name"    : result.get("name", "Unknown"),
            "address" : result.get("formatted_address", "No address"),
            "rating"  : result.get("rating", "N/A"),
            "place_id": place_id,
            "maps_url": f"https://www.google.com/maps/place/?q=place_id:{place_id}",
        }
        places.append(place)
    map_html = ""
    if places:
        first_place_id = places[0]["place_id"]
        map_html = build_embed_html(first_place_id, query)

    return {"places": places, "map_html": map_html, "error": None}


def build_embed_html(place_id: str, query: str) -> str:
    embed_url = (
        f"https://www.google.com/maps/embed/v1/place"
        f"?key={GOOGLE_MAPS_API_KEY}"
        f"&q=place_id:{place_id}"
        f"&zoom=15"
    )

    return f"""
<div style="width:100%; border-radius:12px; overflow:hidden; margin:12px 0;">
  <iframe
    width="100%"
    height="350"
    style="border:0; display:block;"
    loading="lazy"
    allowfullscreen
    referrerpolicy="no-referrer-when-downgrade"
    src="{embed_url}">
  </iframe>
</div>
"""

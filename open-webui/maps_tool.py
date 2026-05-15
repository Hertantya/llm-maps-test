import json
import httpx
from pydantic import BaseModel, Field

class Tools:
    class Valves(BaseModel):
        backend_url: str = Field(
            default="http://localhost:8000",
            description="URL of your FastAPI backend",
        )
        user_location: str = Field(
            default="",
            description="Your city/area to bias map results (e.g. 'Jakarta, Indonesia')",
        )

    def __init__(self):
        self.valves = self.Valves()

    async def search_maps(
        self,
        query: str,
        __event_emitter__=None,
    ) -> str:
        if __event_emitter__:
            await __event_emitter__(
                {
                    "type"  : "status",
                    "data"  : {"description": "Searching Google Maps...", "done": False},
                }
            )

        payload = {
            "message" : query,
            "location": self.valves.user_location,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.valves.backend_url}/query",
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.RequestError:
            return "Could not connect to the maps backend. Is it running?"
        except httpx.HTTPStatusError as e:
            return f" Backend error: {e.response.status_code}"

        if __event_emitter__:
            await __event_emitter__(
                {
                    "type": "status",
                    "data": {"description": "Map loaded!", "done": True},
                }
            )

        if not data.get("is_location_query"):
            return data.get("llm_reply", "I can help you find places on a map!")

        places = data.get("places", [])
        map_html = data.get("map_html", "")
        llm_reply = data.get("llm_reply", "Here are some places I found!")
        error = data.get("error")

        if error:
            return f" {error}"

        if not places:
            return "I couldn't find any places matching your query. Try being more specific!"

        cards_html = ""
        for i, place in enumerate(places):
            rating_display = f"{place['rating']}" if place["rating"] != "N/A" else ""
            cards_html += f"""
<div style="
  border: 1px solid #e0e0e0;
  border-radius: 10px;
  padding: 12px 16px;
  margin: 8px 0;
  background: #fafafa;
">
  <strong>{i + 1}. {place['name']}</strong>
  {f'<span style="margin-left:8px; color:#f59e0b;">{rating_display}</span>' if rating_display else ''}
  <div style="color: #666; font-size: 0.9em; margin-top: 4px;">{place['address']}</div>
  <a href="{place['maps_url']}" target="_blank"
     style="display:inline-block; margin-top:8px; color:#1a73e8; font-size:0.9em;">
    Open in Google Maps ↗
  </a>
</div>
"""

        return f"""
<div>
  <p><strong>{llm_reply}</strong></p>
  {map_html}
  <div style="margin-top: 12px;">
    <strong>Nearby places:</strong>
    {cards_html}
  </div>
</div>
"""
import os
import json
import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from pydantic import BaseModel
from dotenv import load_dotenv

from maps_service import search_places

load_dotenv()

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="LLM Maps API",
    description="Local LLM + Google Maps backend",
    version="1.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL    = os.getenv("OLLAMA_MODEL", "llama3")
RATE_LIMIT      = os.getenv("RATE_LIMIT_PER_MINUTE", "20")


class QueryRequest(BaseModel):
    message : str
    location: str = ""


class PlaceResult(BaseModel):
    name    : str
    address : str
    rating  : str | float
    maps_url: str


class MapsResponse(BaseModel):
    """What we send back to Open WebUI."""
    is_location_query: bool
    llm_reply        : str
    places           : list[PlaceResult]
    map_html         : str
    error            : str | None = None


INTENT_SYSTEM_PROMPT = """
You are a helpful assistant that extracts location search intent from user messages.

Respond ONLY with a valid JSON object in this exact format — no other text:
{
  "is_location_query": true or false,
  "search_query": "the extracted place search query, or empty string if not a location query",
  "friendly_reply": "a short friendly sentence to show the user before the map"
}

Examples:
User: "Where can I eat sushi near me?"
{"is_location_query": true, "search_query": "sushi restaurant", "friendly_reply": "Here are some sushi places I found for you!"}

User: "What is the capital of France?"
{"is_location_query": false, "search_query": "", "friendly_reply": ""}

User: "Find me a coffee shop in Bandung"
{"is_location_query": true, "search_query": "coffee shop Bandung Indonesia", "friendly_reply": "Here are some coffee shops in Bandung!"}
""".strip()


async def ask_llm_for_intent(user_message: str, location_hint: str) -> dict:
    user_content = user_message
    if location_hint:
        user_content += f" (User is located near: {location_hint})"

    payload = {
        "model" : OLLAMA_MODEL,
        "prompt": user_content,
        "system": INTENT_SYSTEM_PROMPT,
        "stream": False, 
        "format": "json", 
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            return json.loads(data["response"])
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            raise HTTPException(status_code=503, detail=f"Ollama is unreachable: {e}")
        except (json.JSONDecodeError, KeyError):
            return {
                "is_location_query": False,
                "search_query"     : "",
                "friendly_reply"   : "",
            }



@app.get("/health")
async def health_check():
    """Simple liveness endpoint. Open WebUI or Docker can ping this."""
    return {"status": "ok", "model": OLLAMA_MODEL}


@app.post("/query", response_model=MapsResponse)
@limiter.limit(f"{RATE_LIMIT}/minute") 
async def handle_query(request: Request, body: QueryRequest):
    intent = await ask_llm_for_intent(body.message, body.location)

    if not intent.get("is_location_query"):
        return MapsResponse(
            is_location_query=False,
            llm_reply="I can help you find places and show them on a map. "
                      "Try asking something like 'Find me a coffee shop in Jakarta'.",
            places=[],
            map_html="",
        )

    search_query = intent.get("search_query", body.message)
    friendly_reply = intent.get("friendly_reply", "Here are some places I found!")

    maps_result = await search_places(
        query=search_query,
        location_bias=body.location,
    )

    if maps_result["error"]:
        return MapsResponse(
            is_location_query=True,
            llm_reply="I found your query but had trouble fetching map results.",
            places=[],
            map_html="",
            error=maps_result["error"],
        )

    places = [
        PlaceResult(
            name    =p["name"],
            address =p["address"],
            rating  =p["rating"],
            maps_url=p["maps_url"],
        )
        for p in maps_result["places"]
    ]

    return MapsResponse(
        is_location_query=True,
        llm_reply=friendly_reply,
        places=places,
        map_html=maps_result["map_html"],
    )


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("BACKEND_PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)

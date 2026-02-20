"""
AgriBot — app.py
================
Serves index.html and chatbot.html,
proxies Groq chat API with key from .env.

.env file:
    GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxx
    OPENWEATHER_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

Run:
    pip install -r requirements.txt
    uvicorn app:app --host 0.0.0.0 --port 8000 --reload
"""

import os
import json
import logging
from pathlib import Path
from typing import AsyncGenerator

import httpx
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

# ─────────────────────────────────────────────
# Load .env
# ─────────────────────────────────────────────
load_dotenv()

GROQ_API_KEY      = os.getenv("GROQ_API_KEY")
OPENWEATHER_KEY   = os.getenv("OPENWEATHER_API_KEY")

if not GROQ_API_KEY:
    raise RuntimeError(
        "\n[!] GROQ_API_KEY not set.\n"
        "    Create a .env file:\n"
        "      GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx\n"
        "    Free key → https://console.groq.com\n"
    )

if not OPENWEATHER_KEY:
    raise RuntimeError(
        "\n[!] OPENWEATHER_API_KEY not set.\n"
        "    Add to your .env file:\n"
        "      OPENWEATHER_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\n"
        "    Free key → https://openweathermap.org/api\n"
    )

BASE_DIR      = Path(__file__).parent
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

# ─────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("agribot")

# ─────────────────────────────────────────────
# App
# ─────────────────────────────────────────────
app = FastAPI(title="AgriBot", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# Serve HTML pages
# ─────────────────────────────────────────────

@app.get("/", tags=["Pages"])
def index():
    p = BASE_DIR / "index.html"
    if not p.exists():
        raise HTTPException(404, "index.html not found next to app.py")
    return FileResponse(p, media_type="text/html")


@app.get("/chatbot", tags=["Pages"])
@app.get("/chatbot.html", tags=["Pages"])
def chatbot():
    p = BASE_DIR / "chatbot.html"
    if not p.exists():
        raise HTTPException(404, "chatbot.html not found next to app.py")
    return FileResponse(p, media_type="text/html")


# ─────────────────────────────────────────────
# Groq proxy  →  POST /api/chat
# chatbot.html posts here; the API key never leaves the server.
# Supports streaming (SSE) exactly as the browser expects.
# ─────────────────────────────────────────────

@app.post("/api/chat", tags=["Chat"])
async def chat(request: Request):
    body = await request.body()

    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(400, "Invalid JSON body")

    headers = {
        "Content-Type":  "application/json",
        "Authorization": f"Bearer {GROQ_API_KEY}",
    }

    if payload.get("stream", False):
        async def stream_groq() -> AsyncGenerator[bytes, None]:
            async with httpx.AsyncClient(timeout=60) as client:
                async with client.stream(
                    "POST", GROQ_CHAT_URL,
                    headers=headers,
                    content=body,
                ) as r:
                    if r.status_code != 200:
                        yield b"data: " + await r.aread() + b"\n\n"
                        return
                    async for chunk in r.aiter_bytes():
                        yield chunk

        return StreamingResponse(
            stream_groq(),
            media_type="text/event-stream",
            headers={
                "Cache-Control":     "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(GROQ_CHAT_URL, headers=headers, content=body)
    return JSONResponse(r.json(), status_code=r.status_code)


# ─────────────────────────────────────────────
# Weather proxy  (key stays server-side)
# index.html calls /api/weather/* instead of OpenWeatherMap directly
# ─────────────────────────────────────────────

OW_BASE = "https://api.openweathermap.org"

async def _ow_get(path: str, params: dict) -> JSONResponse:
    """Forward a GET request to OpenWeatherMap with the server-side key."""
    if not OPENWEATHER_KEY:
        raise HTTPException(503,
            "OPENWEATHER_API_KEY not set in .env — "
            "get a free key at openweathermap.org/api")
    params["appid"] = OPENWEATHER_KEY
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(OW_BASE + path, params=params)
    return JSONResponse(r.json(), status_code=r.status_code)


@app.get("/api/weather/current", tags=["Weather"])
async def weather_current(q: str, units: str = "metric"):
    return await _ow_get("/data/2.5/weather", {"q": q, "units": units})


@app.get("/api/weather/forecast", tags=["Weather"])
async def weather_forecast(q: str, units: str = "metric"):
    return await _ow_get("/data/2.5/forecast", {"q": q, "units": units})


@app.get("/api/weather/reverse", tags=["Weather"])
async def weather_reverse(lat: float, lon: float, limit: int = 1):
    return await _ow_get("/geo/1.0/reverse", {"lat": lat, "lon": lon, "limit": limit})


# ─────────────────────────────────────────────
# OpenWeatherMap proxy  (key stays on server)
# ─────────────────────────────────────────────

OW_BASE = "https://api.openweathermap.org"

@app.get("/api/weather/current", tags=["Weather"])
async def weather_current(q: str):
    """Proxy → OWM current weather."""
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            f"{OW_BASE}/data/2.5/weather",
            params={"q": q, "units": "metric", "appid": OPENWEATHER_KEY},
        )
    if r.status_code != 200:
        raise HTTPException(r.status_code, r.json().get("message", "OWM error"))
    return JSONResponse(r.json())


@app.get("/api/weather/forecast", tags=["Weather"])
async def weather_forecast(q: str):
    """Proxy → OWM 5-day / 3-hour forecast."""
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            f"{OW_BASE}/data/2.5/forecast",
            params={"q": q, "units": "metric", "appid": OPENWEATHER_KEY},
        )
    if r.status_code != 200:
        raise HTTPException(r.status_code, r.json().get("message", "OWM error"))
    return JSONResponse(r.json())


@app.get("/api/weather/reverse", tags=["Weather"])
async def weather_reverse(lat: float, lon: float):
    """Proxy → OWM reverse geocoding (lat/lon → city name)."""
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            f"{OW_BASE}/geo/1.0/reverse",
            params={"lat": lat, "lon": lon, "limit": 1, "appid": OPENWEATHER_KEY},
        )
    if r.status_code != 200:
        raise HTTPException(r.status_code, "Reverse geocode failed")
    return JSONResponse(r.json())


# ─────────────────────────────────────────────
# Health check
# ─────────────────────────────────────────────

@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "ok",
        "groq_key":    "loaded" if GROQ_API_KEY    else "missing",
        "weather_key": "loaded" if OPENWEATHER_KEY else "missing",
    }


# ─────────────────────────────────────────────
# Run
# ─────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
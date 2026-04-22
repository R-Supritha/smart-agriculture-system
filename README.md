# 🌱 AgriBot — AI Agriculture Assistant

AgriBot is a FastAPI-based backend application that serves a chatbot interface and provides weather insights for agriculture use cases. It integrates with **Groq API** for AI chat and **OpenWeatherMap API** for real-time weather data.

---

## 🚀 Features

* 🤖 AI-powered chatbot (via Groq API)
* 🌦️ Real-time weather & forecast data
* 🔐 Secure API key handling (server-side only)
* ⚡ Streaming responses (SSE support)
* 🌐 Static HTML serving (index + chatbot UI)
* 🔄 Reverse geocoding (lat/lon → location)

---

## 📁 Project Structure

```
AgriBot/
│── app.py
│── index.html
│── chatbot.html
│── .env
```

---

## ⚙️ Setup Instructions

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd AgriBot
```

---

### 2. Create virtual environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate   # Windows
source venv/bin/activate  # Mac/Linux
```

---

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

### 4. Configure Environment Variables

Create a `.env` file in the root directory:

```
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
OPENWEATHER_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

* Get Groq API Key: [https://console.groq.com](https://console.groq.com)
* Get OpenWeatherMap Key: [https://openweathermap.org/api](https://openweathermap.org/api)

---

## ▶️ Running the Application

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

App will be available at:

```
http://localhost:8000
```

---

## 🌐 Available Routes

### 📄 Pages

* `/` → Serves `index.html`
* `/chatbot` → Serves chatbot UI

---

### 🤖 Chat API

* `POST /api/chat`

  * Proxies requests to Groq API
  * Supports streaming (SSE)

---

### 🌦️ Weather API

* `GET /api/weather/current?q=city`
* `GET /api/weather/forecast?q=city`
* `GET /api/weather/reverse?lat=...&lon=...`

---

### ❤️ Health Check

* `GET /health`

Response:

```json
{
  "status": "ok",
  "groq_key": "loaded",
  "weather_key": "loaded"
}
```

---

## 🔄 How It Works

### Chat Flow

1. Frontend sends request → `/api/chat`
2. Backend adds API key securely
3. Request forwarded to Groq API
4. Response streamed back to UI

---

### Weather Flow

1. Frontend calls `/api/weather/*`
2. Backend injects API key
3. Fetches data from OpenWeatherMap
4. Returns JSON response

---

## 🙌 Acknowledgements

* Groq API for fast LLM inference
* OpenWeatherMap for weather data

---

If you want, I can also:

* Create a **GitHub repo description + tags**
* Add **badges (build, license, etc.)**
* Or generate a **frontend README + screenshots style** 🚀

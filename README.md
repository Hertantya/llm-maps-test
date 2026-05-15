# 🗺️ LLM Maps App
## Setup Guide
### 1. Clone the Repository

Open a terminal and run:

```bash
git clone https://github.com/Hertantya/llm-maps-test.git
cd llm-map-apps
```

---

### 2. Get a Google Maps API Key

You need a Google Maps API key to fetch place data. A new Google Cloud account comes with free credits.

**Step 1 — Create a Google Cloud project**
1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Click **Select a project** → **New Project**
3. Name it `llm-maps-app` → **Create**

**Step 2 — Enable the required APIs**

In the left menu go to **APIs & Services → Library** and enable these three:
- ✅ Places API
- ✅ Maps Embed API
- ✅ Geocoding API

**Step 3 — Create an API key**
1. Go to **APIs & Services → Credentials**
2. Click **+ Create Credentials → API Key**
3. Copy the key that appears

**Step 4 — Restrict the key (important for security)**
1. Click on your new API key to open its settings
2. Under **API restrictions** → select **Restrict key** → choose the 3 APIs above
3. Under **Application restrictions** → set to **IP addresses** → add your machine's IP
4. Click **Save**

> ⚠️ Never share your API key or commit it to GitHub. It gives access to your Google billing account.

---

### 3. Configure Environment Variables

Copy the example environment file:

```bash
# Windows (PowerShell)
Copy-Item .env.example .env

# Mac / Linux
cp .env.example .env
```

Open `.env` in any text editor and fill in your values:

```env
# Paste your Google Maps API key here
GOOGLE_MAPS_API_KEY=paste_your_key_here

# The AI model to use (qwen2.5:3b is recommended for speed)
OLLAMA_MODEL=qwen2.5:3b

# Port for the backend API
BACKEND_PORT=8000

# Max requests per minute per user (protects your Maps quota)
RATE_LIMIT_PER_MINUTE=20
```

Save the file.

---

### 4. Start the Application

Make sure Docker Desktop is open and running (you should see the whale icon in your taskbar).

In your terminal, navigate to the `docker` folder and run:

```bash
cd docker
docker compose up --build
```

The first time you run this it will download the required images — this can take **5–15 minutes** depending on your internet speed. You will see lots of logs scrolling — this is normal.

The app is ready when you see this line in the terminal:
```
open-webui  |  INFO  Application startup complete.
```

> ⚠️ **Keep this terminal open.** Closing it stops all services.

---

### 5. Download the AI Model

Open a **new terminal tab** (keep the previous one running) and run:

```bash
docker exec -it ollama ollama pull qwen2.5:3b
```

This downloads the AI model (~1.9 GB). You'll see a progress bar:
```
pulling manifest
pulling abc123... ████████░░ 78% 1.5 GB/1.9 GB
```

When it finishes you'll see `success`. You only need to do this once — the model is saved permanently.

---

### 6. Add the Maps Tool to Open WebUI

Open your browser and go to **http://localhost:3000**

**First time only:** Create a local account (name, email, password). This is stored only on your machine — no internet account is created.

**Add the Maps Tool:**

1. Click the **Workspace** icon on the left sidebar (looks like a circuit/nodes shape — 4th icon)
2. Click the **Tools** tab at the top
3. Click **+ New Tool** in the top right
4. Open the file `open-webui/maps_tool.py` from this project, select all the text, and paste it into the editor
5. Click **Save**

**Configure the tool:**

1. Next to the Maps Tool in the list, click the ⚙️ settings icon
2. Set **Backend Url** to:
   ```
   http://host.docker.internal:8000
   ```
3. Set **User Location** to your city (e.g. `Jakarta, Indonesia`)
4. Click **Save**

---

## Using the App

1. Go to **http://localhost:3000**
2. At the top, make sure the model is set to **qwen2.5:3b**
3. Click the **+** button at the bottom left of the chat input
4. Toggle **Maps Tool** to ON (green)
5. Type a question and press Enter

**Example queries to try:**
```
Find me a good coffee shop in Jakarta Selatan
Where can I eat sushi near Sudirman?
Show me tourist attractions in Yogyakarta
Best rooftop restaurants in Jakarta
Find a pharmacy near Kemang
```

The app will show a "Searching Google Maps..." indicator, then respond with:
- 🗺️ An embedded interactive map
- 📍 A list of places with ratings and addresses
- 🔗 "Open in Google Maps" links for each place

---

## Project Structure

```
llm-map-apps/
├── backend/
│   ├── main.py            # FastAPI server — handles requests and routing
│   ├── maps_service.py    # Google Maps API integration
│   ├── requirements.txt   # Python dependencies
│   └── Dockerfile         # How to containerise the backend
├── open-webui/
│   └── maps_tool.py       # Open WebUI plugin — paste this into the UI
├── docker/
│   └── docker-compose.yml # Runs all 3 services together
├── .env                   # Your secret config (never commit this!)
├── .env.example           # Safe template — shows what variables are needed
├── .gitignore             # Prevents .env from being committed
└── README.md              # This file
```

---

## Troubleshooting

**`localhost:3000` shows "This page isn't working"**
Open WebUI is still loading. Wait 1–2 minutes and refresh. Check the terminal for `Application startup complete.`

**"Searching Google Maps..." appears but no results show**
- Check that your `GOOGLE_MAPS_API_KEY` in `.env` is a real key (not the placeholder)
- Make sure you enabled **Places API** and **Maps Embed API** in Google Cloud Console
- Restart the backend: `docker compose restart backend`

**The AI response is very slow**
Switch to a smaller model. In a new terminal:
```bash
docker exec -it ollama ollama pull qwen2.5:3b
docker exec -it ollama ollama rm llama3
```
Then select `qwen2.5:3b` in the Open WebUI model dropdown.

**Maps Tool not appearing in chat**
Make sure you clicked the `+` button at the bottom of the chat input and toggled the Maps Tool ON (green). It must be enabled per chat session.

**`docker compose up` fails with "cannot connect to Docker"**
Docker Desktop is not running. Open it from the Start menu and wait for the whale icon to stop animating, then try again.

**Port 3000 or 8000 already in use**
Another program is using that port. Either stop that program, or change the port numbers in `docker/docker-compose.yml` and restart.

---

## Stopping the App

To stop all services, go to the terminal where `docker compose up` is running and press `Ctrl + C`.

To start again later (models and data are preserved):
```bash
cd docker
docker compose up
```
No need for `--build` unless you changed the code.

---

## Tech Stack

| Component | Technology |
|---|---|
| Chat Interface | [Open WebUI](https://github.com/open-webui/open-webui) |
| Local AI Model | [Ollama](https://ollama.com) + qwen2.5:3b |
| Backend API | [FastAPI](https://fastapi.tiangolo.com) (Python) |
| Maps Data | [Google Maps Places API](https://developers.google.com/maps/documentation/places/web-service) |
| Map Display | [Google Maps Embed API](https://developers.google.com/maps/documentation/embed) |
| Containerisation | [Docker](https://www.docker.com) + Docker Compose |

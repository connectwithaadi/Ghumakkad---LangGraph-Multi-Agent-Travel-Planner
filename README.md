# 🌍 Ghumakkad AI — LangGraph Multi-Agent Travel Planner

**Plan your next journey with AI, or discover Indian destinations that feel like your dream international location.**

<p align="center">
  <a href="https://ghumakkad-lang-graph-multi-agent-tr.vercel.app/"><strong>🚀 Live Demo — Try Ghumakkad AI</strong></a>
</p>

<p align="center">
  <img src="docs/screenshots/ghumakkad-travel-planner.png" alt="Ghumakkad AI Travel Planner interface" width="85%">
</p>

Ghumakkad AI is an AI-powered travel companion built with **FastAPI, LangGraph, Groq, MCP, Tavily, OpenWeather and PostgreSQL**. It combines a multi-agent travel-planning workflow with a separate **Destination Twin** recommendation engine.

---

## ✨ Features

### ✈️ 1. AI Travel Planner

Describe your trip in natural language, for example:

> Plan a 5-day trip to Japan from India with flights, hotels, weather and sightseeing.

The LangGraph workflow coordinates specialised agents:

- **Flight Agent** — provides route guidance, likely airports, airline context and booking advice. Live flight information depends on AviationStack API access and subscription permissions.
- **Hotel Agent** — searches for hotel suggestions and travel information using Tavily.
- **Weather Agent** — retrieves current weather and a short forecast for the extracted destination city.
- **Itinerary Agent** — creates a practical day-by-day itinerary using the available trip information.
- **Final Agent** — combines the agent outputs into one organised travel response.

The workflow uses a PostgreSQL checkpointer to persist conversation state through a thread ID.

### 🌏 2. Destination Twin — Find Your Destination in India

Have a dream international destination in mind? Destination Twin suggests Indian places with similar characteristics.

For example:
- Switzerland → Indian Himalayan destinations such as Gulmarg, Auli or Manali.
- Bali → Indian coastal or island destinations such as Goa and the Andaman Islands.

The engine analyses the international destination and compares it with curated Indian destination profiles across:

| Matching dimension | Default weight |
|---|---:|
| Climate | 30% |
| Landscape | 25% |
| Nature | 20% |
| Experience | 15% |
| Season | 10% |

You can also prioritise climate, landscape or experience matching.

**Note:** Similarity scores are qualitative comparisons based on curated destination tags. They are not measured climate scores, live weather comparisons or guarantees that two destinations will feel identical.

---

## 🖥️ Application Screenshots

### Travel Planner
![Ghumakkad AI — Travel Planner](docs/screenshots/ghumakkad-travel-planner.png)

### Destination Twin
![Ghumakkad AI — Destination Twin](docs/screenshots/ghumakkad-destination-twin.png)

[Open the live application](https://ghumakkad-lang-graph-multi-agent-tr.vercel.app/)

---

## 🧠 Architecture

### Travel Planner workflow

```text
User Request
    |
    v
FastAPI
    |
    v
LangGraph Travel Workflow
    |
    +--> Flight Agent
    |
    +--> Hotel Agent ------> Tavily MCP
    |
    +--> Weather Agent ----> OpenWeather / Weather MCP
    |
    +--> Itinerary Agent
    |
    +--> Final Agent
    |
    v
Travel Plan Response

PostgreSQL <---- LangGraph Checkpointer
```

### Destination Twin workflow

```text
International Destination + Month + Matching Preference
                    |
                    v
          Destination Analysis (Groq)
                    |
                    v
        Structured Destination Profile
                    |
                    v
       Compare with Curated India Profiles
                    |
                    v
       Weighted Similarity Calculation
                    |
                    v
        Top 5 Indian Destination Twins
```

---

## 🛠️ Tech Stack

| Area | Technologies |
|---|---|
| Backend API | FastAPI, Uvicorn, Pydantic |
| Agent orchestration | LangGraph |
| LLM | Groq — `openai/gpt-oss-120b` |
| Tool integration | Model Context Protocol (MCP), LangChain MCP Adapters |
| Web search | Tavily MCP |
| Weather | OpenWeather API / custom Weather MCP server |
| Flight data integration | AviationStack MCP (subject to API plan access) |
| Persistence | PostgreSQL, LangGraph Postgres Checkpointer, Psycopg |
| Frontend | HTML, CSS, JavaScript |
| Templates | Jinja2 |
| Deployment | Vercel (FastAPI), Render PostgreSQL |

---

## 📁 Project Structure

```text
Ghumakkad/
├── app.py                       # FastAPI application and API routes
├── backend.py                   # LangGraph travel-planning workflow
├── mcp_client.py                # MCP clients and external API integrations
├── destination_twin.py          # Destination Twin matching engine
├── custom_weather_mcp_server.py # Local OpenWeather MCP server
├── requirements.txt             # Python dependencies
├── .env                         # Local environment variables (not committed)
├── templates/
│   └── index.html               # Main application interface
├── static/
│   ├── style.css                # Application styling
│   └── script.js                # Frontend interactions and API calls
└── README.md
```

---

## ⚙️ Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/connectwithaadi/Ghumakkad---LangGraph-Multi-Agent-Travel-Planner.git
cd Ghumakkad---LangGraph-Multi-Agent-Travel-Planner
```

### 2. Create and activate a virtual environment

Using `uv`:

```bash
uv venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
uv pip install -r requirements.txt
```

You can also use Python's `venv` and `pip install -r requirements.txt`.

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
AVIATIONSTACK_API_KEY=your_aviationstack_api_key
OPENWEATHER_API_KEY=your_openweather_api_key
DATABASE_URL=your_postgresql_connection_url
DEFAULT_ORIGIN_IATA=DEL
```

- Get a Groq API key from [Groq Console](https://console.groq.com/).
- Get a Tavily API key from [Tavily](https://tavily.com/).
- Get an AviationStack API key from [AviationStack](https://aviationstack.com/).
- Get an OpenWeather API key from [OpenWeather](https://openweathermap.org/api).
- Use a PostgreSQL connection URL from your database provider. For Render, use the **External Database URL** when connecting from Vercel.

Do not commit your `.env` file or expose API keys in screenshots, logs, or source code.

### 4. Run the application locally

```bash
uv run uvicorn app:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

Health check:

```text
http://127.0.0.1:8000/health
```

---

## 🔌 API Endpoints

### Health check

`GET /health`

Example response:

```json
{
  "status": "ok",
  "message": "Ghumakkad AI is running"
}
```

### Travel Planner

`POST /api/travel`

Request:

```json
{
  "message": "Plan a 5-day trip to Japan from India with flights, hotels and sightseeing",
  "thread_id": null
}
```

The response includes the generated answer, thread ID, flight guidance, hotel results, weather information, itinerary and LLM call count.

### Destination Twin

`POST /api/destination-twin`

Request:

```json
{
  "destination": "Switzerland",
  "priority": "both",
  "month": "january"
}
```

Supported `priority` values:
- `both` — climate, landscape and experience similarity.
- `climate` — gives climate similarity greater weight.
- `landscape` — gives landscape similarity greater weight.
- `experience` — gives travel experience similarity greater weight.

The `month` field is optional. Use a month name such as `january` or `november`.

---

## ☁️ Deployment Notes

The project is configured for a Vercel deployment with a Render-hosted PostgreSQL database.

Set the required environment variables in **Vercel → Project → Settings → Environment Variables**. Do not upload the local `.env` file.

### Production integration notes

- Tavily uses its remote Streamable HTTP MCP endpoint.
- In the Vercel environment, the local AviationStack stdio MCP subprocess is not started. Flight guidance may still be generated, but live AviationStack MCP data is unavailable in this configuration.
- In the Vercel environment, weather requests use the OpenWeather HTTP API rather than starting the local weather MCP subprocess.
- Local development can continue to use the AviationStack and custom Weather MCP stdio servers when the required tools are installed.
- PostgreSQL must be reachable from Vercel. Use the database provider's external connection URL and required SSL settings.

Deployment status and external API availability depend on the configured environment variables, provider plans and service availability.

---

## ⚠️ Limitations

- Flight information is not guaranteed to be live. AviationStack functions may be restricted by the active subscription plan.
- Hotel suggestions are search results, not confirmed reservations or live availability.
- Weather information depends on OpenWeather coverage and the destination city resolved from the user's request.
- Destination Twin uses a curated set of Indian destination profiles. Similarity results are estimates and may not reflect current local weather or temporary travel conditions.
- API rate limits, model token limits and third-party service outages can affect responses.

---

## 🔮 Future Improvements

- Add more Indian destination profiles and richer seasonal climate data.
- Improve destination extraction and support multi-city trips.
- Add live flight search through an enabled flight-data provider.
- Add hotel pricing and booking integrations.
- Add itinerary export and shareable trip plans.
- Add automated tests, observability and response evaluation.

---

## 👨‍💻 Author

**Aditya Kumar Singh**

- GitHub: [@connectwithaadi](https://github.com/connectwithaadi)

---

## 📄 License

No license has been specified yet. All rights are reserved unless a license is added to this repository.

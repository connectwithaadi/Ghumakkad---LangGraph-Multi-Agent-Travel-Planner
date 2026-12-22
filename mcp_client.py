import os
import sys
import certifi
import shutil
from pathlib import Path

import requests
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq

# SSL configuration
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = os.getenv("AVIATIONSTACK_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
IS_VERCEL = os.getenv("VERCEL") == "1"

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing. Add it to your deployment environment variables.")
if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY is missing. Add it to your deployment environment variables.")

llm = ChatGroq(model="openai/gpt-oss-120b", api_key=GROQ_API_KEY)

UVX_PATH = shutil.which("uvx")
if not UVX_PATH:
    uv_path = shutil.which("uv")
    if uv_path:
        uvx_name = "uvx.exe" if os.name == "nt" else "uvx"
        candidate = Path(uv_path).with_name(uvx_name)
        if candidate.exists():
            UVX_PATH = str(candidate)

WEATHER_SERVER_PATH = BASE_DIR / "custom_weather_mcp_server.py"

mcp_servers = {
    "tavily": {
        "transport": "streamable_http",
        "url": f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}"
    }
}

if not IS_VERCEL:
    if not UVX_PATH:
        raise FileNotFoundError("uvx executable not found. Install uv and ensure uvx is available in PATH.")
    if not WEATHER_SERVER_PATH.exists():
        raise FileNotFoundError(f"Weather MCP server not found: {WEATHER_SERVER_PATH}")

    mcp_servers["aviationstack"] = {
        "transport": "stdio",
        "command": UVX_PATH,
        "args": ["aviationstack-mcp"],
        "env": {"AVIATION_STACK_API_KEY": AVIATION_STACK_API_KEY or ""}
    }
    mcp_servers["weather"] = {
        "transport": "stdio",
        "command": sys.executable,
        "args": [str(WEATHER_SERVER_PATH)],
        "env": {"OPENWEATHER_API_KEY": OPENWEATHER_API_KEY or ""}
    }

client = MultiServerMCPClient(mcp_servers)


async def get_all_tools():
    tools = await client.get_tools()
    print("\nAvailable MCP Tools:\n")
    for tool in tools:
        print(tool.name)
    return tools


search_tool = None
aviation_tools = {}
_mcp_initialized = False


async def initialize_mcp():
    global search_tool, aviation_tools, _mcp_initialized
    if _mcp_initialized:
        return

    tools = await client.get_tools()
    print("\nAvailable MCP Tools:\n")
    for tool in tools:
        print(tool.name)

    search_tool = next((tool for tool in tools if tool.name == "tavily_search"), None)
    if search_tool is None:
        raise RuntimeError("Tavily search tool was not found.")

    aviation_tools = {
        tool.name: tool for tool in tools
        if tool.name not in ("tavily_search", "get_current_weather", "get_forecast")
    }
    _mcp_initialized = True


async def tavily_mcp_search(query: str):
    await initialize_mcp()
    return await search_tool.ainvoke({"query": query})


async def aviation_mcp_call(tool_name: str, tool_args: dict = None):
    if IS_VERCEL:
        raise RuntimeError(
            "Live AviationStack MCP tools are not enabled on this Vercel deployment. "
            "Flight guidance can still be generated, but live aviation API data is unavailable."
        )
    await initialize_mcp()
    tool = aviation_tools.get(tool_name)
    if tool is None:
        raise ValueError(f"Aviation tool '{tool_name}' not found. Available tools: {list(aviation_tools.keys())}")
    return await tool.ainvoke(tool_args or {})


weather_tool = None
forecast_tool = None


async def initialize_weather_tools():
    global weather_tool, forecast_tool
    if IS_VERCEL:
        return
    if weather_tool is not None and forecast_tool is not None:
        return

    tools = await client.get_tools()
    weather_tool = next((t for t in tools if t.name == "get_current_weather"), None)
    forecast_tool = next((t for t in tools if t.name == "get_forecast"), None)
    if weather_tool is None or forecast_tool is None:
        raise RuntimeError("Weather MCP tools could not be initialized.")


def _openweather_get(endpoint: str, city: str):
    if not OPENWEATHER_API_KEY:
        raise RuntimeError("OPENWEATHER_API_KEY is missing in deployment environment variables.")

    response = requests.get(
        f"https://api.openweathermap.org/data/2.5/{endpoint}",
        params={"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"},
        timeout=15
    )
    if response.status_code == 404:
        raise ValueError(
            f"OpenWeather could not find '{city}'. Please enter a city name "
            "(for example, Seoul instead of South Korea)."
        )
    response.raise_for_status()
    return response.json()


async def weather_mcp_search(city: str):
    if IS_VERCEL:
        data = _openweather_get("weather", city)
        return {
            "city": data["name"],
            "temperature_c": data["main"]["temp"],
            "feels_like_c": data["main"]["feels_like"],
            "humidity": data["main"]["humidity"],
            "condition": data["weather"][0]["description"],
            "wind_speed": data.get("wind", {}).get("speed")
        }
    await initialize_weather_tools()
    return await weather_tool.ainvoke({"city": city})


async def forecast_mcp_search(city: str):
    if IS_VERCEL:
        data = _openweather_get("forecast", city)
        forecast = []
        for item in data.get("list", [])[:5]:
            forecast.append({
                "datetime": item.get("dt_txt"),
                "temperature": item.get("main", {}).get("temp"),
                "weather": item.get("weather", [{}])[0].get("description")
            })
        return {"city": data.get("city", {}).get("name", city), "forecast": forecast}
    await initialize_weather_tools()
    return await forecast_tool.ainvoke({"city": city})


def extract_destination(query: str):
    prompt = f"""
Identify the travel destination for a weather lookup.

Rules:
- If the user names a city, return that city.
- If the user names only a country, return its capital city because the weather API requires a city.
- If the user names a region or island, return its best-known main city.
- Return only one city name, with no explanation.
- Examples:
  "South Korea for 3 days" -> Seoul
  "Japan trip" -> Tokyo
  "Switzerland holiday" -> Bern
  "Paris for a week" -> Paris

Travel request:
{query}
"""
    response = llm.invoke(prompt)
    destination = response.content.strip().strip('"').strip("'")
    return destination.splitlines()[0].strip()


import os
import sys
import asyncio
import certifi
import shutil
from pathlib import Path
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq

# SSL Configuration
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

# Load environment variables from project root
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = os.getenv("AVIATIONSTACK_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")


# Validate required environment variables
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing in .env")

if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY is missing in .env")

# LLM
llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=GROQ_API_KEY
)


# Resolve UVX executable
UVX_PATH = shutil.which("uvx")

if not UVX_PATH:
    uv_path = shutil.which("uv")

    if uv_path:
        UVX_PATH = str(Path(uv_path).with_name("uvx.exe"))

if not UVX_PATH:
    raise FileNotFoundError(
        "uvx executable not found. Install uv and ensure its directory "
        "is available in PATH."
    )


# Weather MCP server path
WEATHER_SERVER_PATH = BASE_DIR / "custom_weather_mcp_server.py"

if not WEATHER_SERVER_PATH.exists():
    raise FileNotFoundError(
        f"Weather MCP server not found: {WEATHER_SERVER_PATH}"
    )


# MCP Client
client = MultiServerMCPClient(
    {
        "tavily": {
            "transport": "streamable_http",
            "url": (
                f"https://mcp.tavily.com/mcp/"
                f"?tavilyApiKey={TAVILY_API_KEY}"
            )
        },

        "aviationstack": {
            "transport": "stdio",
            "command": UVX_PATH,
            "args": [
                "aviationstack-mcp"
            ],
            "env": {
                "AVIATION_STACK_API_KEY": AVIATION_STACK_API_KEY
            }
        },

        "weather": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [
                str(WEATHER_SERVER_PATH)
            ],
            "env": {
                "OPENWEATHER_API_KEY": OPENWEATHER_API_KEY
            }
        }
    }
)


# Check all MCP tools
async def get_all_tools():

    tools = await client.get_tools()

    print("\nAvailable MCP Tools:\n")

    for tool in tools:
        print(tool.name)

    return tools


###################################
# Tavily and Aviation Tools
###################################

search_tool = None
aviation_tools = {}


async def initialize_mcp():

    global search_tool
    global aviation_tools

    if search_tool is not None and aviation_tools:
        return

    tools = await client.get_tools()

    print("\nAvailable MCP Tools:\n")

    for tool in tools:
        print(tool.name)

    search_tool = next(
        (tool for tool in tools if tool.name == "tavily_search"),
        None
    )

    if search_tool is None:
        raise RuntimeError("Tavily search tool was not found.")

    aviation_tools = {
        tool.name: tool
        for tool in tools
        if tool.name not in ("tavily_search", "get_current_weather", "get_forecast")
    }


async def tavily_mcp_search(query: str):

    await initialize_mcp()

    result = await search_tool.ainvoke(
        {
            "query": query
        }
    )

    return result


async def aviation_mcp_call(
    tool_name: str,
    tool_args: dict = None
):

    await initialize_mcp()

    tool = aviation_tools.get(tool_name)

    if tool is None:
        raise ValueError(
            f"Aviation tool '{tool_name}' not found. "
            f"Available tools: {list(aviation_tools.keys())}"
        )

    result = await tool.ainvoke(
        tool_args or {}
    )

    return result


###################################
# Weather Tools
###################################

weather_tool = None
forecast_tool = None


async def initialize_weather_tools():

    global weather_tool, forecast_tool

    if weather_tool is not None and forecast_tool is not None:
        return

    tools = await client.get_tools()

    weather_tool = next(
        (t for t in tools if t.name == "get_current_weather"),
        None
    )

    forecast_tool = next(
        (t for t in tools if t.name == "get_forecast"),
        None
    )

    if weather_tool is None or forecast_tool is None:
        raise RuntimeError(
            "Weather MCP tools could not be initialized."
        )


async def weather_mcp_search(city: str):

    await initialize_weather_tools()

    return await weather_tool.ainvoke(
        {
            "city": city
        }
    )


async def forecast_mcp_search(city: str):

    await initialize_weather_tools()

    return await forecast_tool.ainvoke(
        {
            "city": city
        }
    )


###################################
# Destination Extractor
###################################

def extract_destination(query: str):

    prompt = f"""
    Extract only the destination city or country.

    Query:
    {query}

    Return only destination name.
    """

    response = llm.invoke(prompt)

    return response.content.strip()

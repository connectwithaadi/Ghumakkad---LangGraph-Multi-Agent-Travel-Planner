
from pathlib import Path
import traceback
import uvicorn

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from backend import run_travel_agent

# Destination Twin will be imported here
from destination_twin import run_destination_twin

# Allow nested event loops
import nest_asyncio
nest_asyncio.apply()


BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Ghumakkad AI",
    description="AI Travel Planner and Destination Twin",
    version="2.0.0"
)


app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static"
)


templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)


# =========================
# Request Models
# =========================

class TravelRequest(BaseModel):
    message: str
    thread_id: str | None = None


class DestinationTwinRequest(BaseModel):
    destination: str
    priority: str = "both"
    month: str | None = None


# =========================
# Home
# =========================

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={}
    )


# =========================
# Existing Travel Planner API
# =========================

@app.post("/api/travel")
async def travel_planner(request_data: TravelRequest):

    try:

        user_message = request_data.message.strip()

        if not user_message:
            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "error": "Message cannot be empty."
                }
            )

        result = run_travel_agent(
            user_input=user_message,
            thread_id=request_data.thread_id
        )

        return JSONResponse(
            content={
                "success": True,
                "thread_id": result["thread_id"],
                "answer": result["answer"],
                "flight_results": result["flight_results"],
                "hotel_results": result["hotel_results"],
                "weather_results": result["weather_results"],
                "itinerary": result["itinerary"],
                "llm_calls": result["llm_calls"],
            }
        )

    except Exception as e:

        print("TRAVEL ERROR:", e)
        traceback.print_exc()

        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": str(e)
            }
        )


# =========================
# NEW: Destination Twin API
# =========================

@app.post("/api/destination-twin")
async def destination_twin(request_data: DestinationTwinRequest):

    try:

        destination = request_data.destination.strip()

        if not destination:
            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "error": "Please enter an international destination."
                }
            )

        result = run_destination_twin(
            destination=destination,
            priority=request_data.priority,
            month=request_data.month
        )

        return JSONResponse(
            content={
                "success": True,
                "result": result
            }
        )

    except Exception as e:

        print("DESTINATION TWIN ERROR:", e)
        traceback.print_exc()

        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": str(e)
            }
        )


# =========================
# Health Check
# =========================

@app.get("/health")
async def health_check():

    return {
        "status": "ok",
        "message": "Ghumakkad AI is running"
    }


@app.get("/favicon.ico")
async def favicon():

    return JSONResponse(content={})


# =========================
# Run Application
# =========================

if __name__ == "__main__":

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )

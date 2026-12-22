
import json
import re
import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing in .env")

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=GROQ_API_KEY,
    temperature=0,
    max_tokens=700,
)


# ============================================================
# INDIAN DESTINATION DATABASE
# Curated qualitative profiles, not live weather measurements.
# ============================================================

INDIAN_DESTINATIONS = [
    {
        "name": "Gulmarg",
        "state": "Jammu and Kashmir",
        "climate": ["cold", "alpine", "snowy", "temperate"],
        "landscape": ["mountains", "snow_peaks", "meadows", "valleys"],
        "nature": ["pine_forests", "snow", "alpine_meadows"],
        "experiences": ["skiing", "snow_adventure", "mountain_views"],
        "seasons": ["winter", "spring", "summer"],
        "description": "Snow-covered mountains, alpine meadows and winter sports."
    },
    {
        "name": "Manali",
        "state": "Himachal Pradesh",
        "climate": ["cold", "temperate", "alpine"],
        "landscape": ["mountains", "valleys", "rivers", "snow_peaks"],
        "nature": ["pine_forests", "waterfalls", "snow", "rivers"],
        "experiences": ["trekking", "snow_adventure", "mountain_views"],
        "seasons": ["winter", "spring", "summer"],
        "description": "Mountain valleys, pine forests, rivers and adventure activities."
    },
    {
        "name": "Auli",
        "state": "Uttarakhand",
        "climate": ["cold", "alpine", "snowy"],
        "landscape": ["mountains", "snow_peaks", "meadows"],
        "nature": ["snow", "alpine_meadows", "forests"],
        "experiences": ["skiing", "snow_adventure", "mountain_views"],
        "seasons": ["winter", "spring", "summer"],
        "description": "Snowy Himalayan slopes and panoramic mountain views."
    },
    {
        "name": "Srinagar",
        "state": "Jammu and Kashmir",
        "climate": ["cold", "temperate", "seasonal"],
        "landscape": ["lakes", "mountains", "valleys"],
        "nature": ["gardens", "lakes", "mountains"],
        "experiences": ["boating", "relaxation", "cultural_exploration"],
        "seasons": ["spring", "summer", "autumn", "winter"],
        "description": "Lakes, gardens, mountain scenery and cultural experiences."
    },
    {
        "name": "Tawang",
        "state": "Arunachal Pradesh",
        "climate": ["cold", "alpine", "temperate"],
        "landscape": ["mountains", "valleys", "lakes"],
        "nature": ["forests", "mountains", "waterfalls"],
        "experiences": ["mountain_views", "cultural_exploration", "trekking"],
        "seasons": ["spring", "summer", "autumn", "winter"],
        "description": "Remote Himalayan landscapes, monasteries and mountain lakes."
    },
    {
        "name": "Munnar",
        "state": "Kerala",
        "climate": ["cool", "temperate", "humid"],
        "landscape": ["hills", "valleys", "tea_plantations"],
        "nature": ["forests", "waterfalls", "greenery"],
        "experiences": ["nature_walks", "relaxation", "wildlife"],
        "seasons": ["winter", "spring", "monsoon", "summer"],
        "description": "Green rolling hills, tea plantations and misty valleys."
    },
    {
        "name": "Coorg",
        "state": "Karnataka",
        "climate": ["cool", "temperate", "humid"],
        "landscape": ["hills", "forests", "valleys"],
        "nature": ["waterfalls", "forests", "wildlife"],
        "experiences": ["nature_walks", "coffee_estates", "relaxation"],
        "seasons": ["winter", "spring", "monsoon", "summer"],
        "description": "Forest-covered hills, coffee plantations and waterfalls."
    },
    {
        "name": "Andaman Islands",
        "state": "Andaman and Nicobar Islands",
        "climate": ["tropical", "warm", "humid"],
        "landscape": ["beaches", "islands", "coral_reefs"],
        "nature": ["marine_life", "coral_reefs", "tropical_forests"],
        "experiences": ["snorkelling", "scuba_diving", "beach_relaxation"],
        "seasons": ["winter", "spring", "summer", "monsoon"],
        "description": "Tropical islands, clear waters and marine biodiversity."
    },
    {
        "name": "Goa",
        "state": "Goa",
        "climate": ["tropical", "warm", "humid"],
        "landscape": ["beaches", "coastline", "rivers"],
        "nature": ["palm_forests", "marine_life", "greenery"],
        "experiences": ["beach_relaxation", "water_sports", "nightlife"],
        "seasons": ["winter", "spring", "summer", "monsoon"],
        "description": "Coastal beaches, tropical scenery and water activities."
    },
    {
        "name": "Rann of Kutch",
        "state": "Gujarat",
        "climate": ["dry", "hot", "arid"],
        "landscape": ["salt_desert", "open_plains", "desert"],
        "nature": ["desert_ecosystem", "grasslands", "wildlife"],
        "experiences": ["desert_exploration", "photography", "cultural_festivals"],
        "seasons": ["winter", "autumn", "spring", "summer"],
        "description": "Vast white salt desert and unique cultural experiences."
    },
    {
        "name": "Spiti Valley",
        "state": "Himachal Pradesh",
        "climate": ["cold", "dry", "high_altitude"],
        "landscape": ["mountains", "desert", "valleys"],
        "nature": ["high_altitude_desert", "mountains", "lakes"],
        "experiences": ["road_trips", "trekking", "photography"],
        "seasons": ["summer", "autumn", "spring"],
        "description": "High-altitude cold desert, dramatic mountains and remote villages."
    },
    {
        "name": "Ooty",
        "state": "Tamil Nadu",
        "climate": ["cool", "temperate", "humid"],
        "landscape": ["hills", "valleys", "tea_plantations"],
        "nature": ["forests", "gardens", "greenery"],
        "experiences": ["nature_walks", "relaxation", "sightseeing"],
        "seasons": ["winter", "spring", "summer", "monsoon"],
        "description": "Pleasant hill-station climate, gardens and green landscapes."
    },
]


# ============================================================
# MONTH / SEASON HELPERS
# ============================================================

MONTH_TO_SEASON = {
    "january": "winter",
    "february": "winter",
    "march": "spring",
    "april": "spring",
    "may": "summer",
    "june": "summer",
    "july": "monsoon",
    "august": "monsoon",
    "september": "monsoon",
    "october": "autumn",
    "november": "autumn",
    "december": "winter",
}


def get_season(month: str | None) -> str | None:
    if not month:
        return None

    return MONTH_TO_SEASON.get(month.strip().lower())


# ============================================================
# DESTINATION PROFILE ANALYSIS
# ============================================================

def analyse_destination(destination: str, month: str | None = None) -> dict:
    season = get_season(month)

    prompt = f"""
Analyse this international travel destination for similarity
matching with destinations in India.

Destination: {destination}
Travel month: {month or "Not specified"}
Season: {season or "Not specified"}

Return ONLY valid JSON with these fields:

{{
  "destination": "destination name",
  "country": "country name",
  "climate": ["cold", "temperate", "tropical", "dry", "humid",
              "hot", "alpine", "snowy", "high_altitude"],
  "landscape": ["mountains", "lakes", "beaches", "valleys",
                "forests", "desert", "islands", "hills"],
  "nature": ["snow", "pine_forests", "waterfalls", "wildlife",
             "marine_life", "greenery", "alpine_meadows"],
  "experiences": ["skiing", "trekking", "beach_relaxation",
                  "water_sports", "nature_walks", "road_trips",
                  "photography", "cultural_exploration"],
  "season": "{season or 'unknown'}",
  "summary": "Short explanation of the destination's character"
}}

Use relevant tags only.
Do not invent exact temperature values.
Return JSON only.
"""

    response = llm.invoke(prompt)
    content = response.content

    if isinstance(content, list):
        content = "".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
        )

    content = str(content).strip()

    # Remove optional Markdown code fences.
    content = re.sub(r"^```(?:json)?\s*", "", content)
    content = re.sub(r"\s*```$", "", content)

    start = content.find("{")
    end = content.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("Could not parse destination analysis from AI response.")

    profile = json.loads(content[start:end + 1])

    profile["season"] = season or profile.get("season", "unknown")

    return profile


# ============================================================
# SIMILARITY CALCULATION
# ============================================================

def calculate_overlap(source_tags: list, candidate_tags: list) -> float:
    source = {str(tag).lower() for tag in source_tags}
    candidate = {str(tag).lower() for tag in candidate_tags}

    if not source or not candidate:
        return 0.0

    intersection = len(source.intersection(candidate))
    union = len(source.union(candidate))

    return intersection / union if union else 0.0


def calculate_similarity(
    target: dict,
    candidate: dict,
    priority: str = "both"
) -> dict:

    climate_score = calculate_overlap(
        target.get("climate", []),
        candidate.get("climate", [])
    )

    landscape_score = calculate_overlap(
        target.get("landscape", []),
        candidate.get("landscape", [])
    )

    nature_score = calculate_overlap(
        target.get("nature", []),
        candidate.get("nature", [])
    )

    experience_score = calculate_overlap(
        target.get("experiences", []),
        candidate.get("experiences", [])
    )

    target_season = target.get("season", "unknown")

    if target_season == "unknown":
        season_score = 0.5
    elif target_season in candidate.get("seasons", []):
        season_score = 1.0
    else:
        season_score = 0.0

    weights = {
        "both": {
            "climate": 0.30,
            "landscape": 0.25,
            "nature": 0.20,
            "experience": 0.15,
            "season": 0.10,
        },
        "climate": {
            "climate": 0.50,
            "landscape": 0.15,
            "nature": 0.15,
            "experience": 0.10,
            "season": 0.10,
        },
        "landscape": {
            "climate": 0.15,
            "landscape": 0.40,
            "nature": 0.20,
            "experience": 0.15,
            "season": 0.10,
        },
        "experience": {
            "climate": 0.15,
            "landscape": 0.15,
            "nature": 0.15,
            "experience": 0.45,
            "season": 0.10,
        },
    }

    selected_weights = weights.get(priority, weights["both"])

    total = (
        climate_score * selected_weights["climate"]
        + landscape_score * selected_weights["landscape"]
        + nature_score * selected_weights["nature"]
        + experience_score * selected_weights["experience"]
        + season_score * selected_weights["season"]
    )

    return {
        "overall": round(total * 100, 1),
        "climate": round(climate_score * 100, 1),
        "landscape": round(landscape_score * 100, 1),
        "nature": round(nature_score * 100, 1),
        "experience": round(experience_score * 100, 1),
        "season": round(season_score * 100, 1),
    }


# ============================================================
# RECOMMENDATION ENGINE
# ============================================================

def generate_recommendations(
    target: dict,
    priority: str = "both",
    limit: int = 5
) -> list:

    recommendations = []

    for destination in INDIAN_DESTINATIONS:

        scores = calculate_similarity(
            target=target,
            candidate=destination,
            priority=priority
        )

        recommendations.append({
            "name": destination["name"],
            "state": destination["state"],
            "description": destination["description"],
            "scores": scores,
            "climate": destination["climate"],
            "landscape": destination["landscape"],
            "experiences": destination["experiences"],
        })

    recommendations.sort(
        key=lambda item: item["scores"]["overall"],
        reverse=True
    )

    return recommendations[:limit]


# ============================================================
# MAIN DESTINATION TWIN FUNCTION
# ============================================================

def run_destination_twin(
    destination: str,
    priority: str = "both",
    month: str | None = None
) -> dict:

    destination = destination.strip()

    if not destination:
        raise ValueError("Please enter an international destination.")

    if priority not in {"both", "climate", "landscape", "experience"}:
        priority = "both"

    if month:
        month = month.strip().lower()

        if month not in MONTH_TO_SEASON:
            raise ValueError("Invalid month provided.")

    # Step 1: Analyse international destination.
    target_profile = analyse_destination(
        destination=destination,
        month=month
    )

    # Step 2: Find matching Indian destinations.
    recommendations = generate_recommendations(
        target=target_profile,
        priority=priority,
        limit=5
    )

    # Step 3: Return structured result.
    return {
        "destination_twin": target_profile.get("destination", destination),
        "country": target_profile.get("country", "Unknown"),
        "travel_month": month or "Not specified",
        "season": target_profile.get("season", "unknown"),
        "priority": priority,
        "analysis": target_profile.get("summary", ""),
        "recommendations": recommendations,
        "matching_method": (
            "Weighted qualitative similarity using curated destination "
            "profiles. Scores are comparative estimates, not measured "
            "climate or live-weather similarity."
        ),
    }

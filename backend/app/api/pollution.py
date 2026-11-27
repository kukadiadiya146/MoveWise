from fastapi import APIRouter, HTTPException, Query, Body
from typing import List, Optional
from app.services.cpcb_pollution import (
    fetch_cpcb_live_data,
    process_cpcb_city_records,
    find_nearest_station
)
from app.api.cities import CITIES

router = APIRouter()


@router.get("/city/{city_id}")
async def get_city_pollution(city_id: str):
    """
    1. City Exploration:
    Retrieve authentic CPCB/OGD air pollution readings for a specific city.
    Includes AQI, PM2.5, PM10, category, timestamp, and monitoring stations.
    """
    city_entry = next((c for c in CITIES if c["id"].lower() == city_id.lower()), None)
    city_name = city_entry["name"] if city_entry else city_id.title()

    records = await fetch_cpcb_live_data(city_filter=city_name)
    result = process_cpcb_city_records(records, city_name)
    return result


@router.get("/compare")
async def compare_cities_pollution(city_ids: str = Query(..., description="Comma-separated city IDs")):
    """
    2. Multiple City Comparison:
    Compare official pollution levels across two or more cities.
    Identifies cities with better/worse air quality and displays measurement timestamps.
    """
    id_list = [c.strip().lower() for c in city_ids.split(",") if c.strip()]
    if len(id_list) < 2:
        raise HTTPException(status_code=400, detail="Provide at least two cities for comparison")

    comparison_results = []
    for cid in id_list:
        city_entry = next((c for c in CITIES if c["id"].lower() == cid), None)
        city_name = city_entry["name"] if city_entry else cid.title()

        records = await fetch_cpcb_live_data(city_filter=city_name)
        data = process_cpcb_city_records(records, city_name)
        comparison_results.append(data)

    # Filter cities with valid government AQI to rank best to worst
    valid_cities = [c for c in comparison_results if c.get("aqi") is not None]
    valid_cities.sort(key=lambda x: x["aqi"])

    best_city = valid_cities[0]["city"] if valid_cities else None
    worst_city = valid_cities[-1]["city"] if valid_cities else None

    return {
        "source": "Central Pollution Control Board (CPCB) - data.gov.in",
        "comparison_count": len(comparison_results),
        "best_air_quality_city": best_city,
        "worst_air_quality_city": worst_city,
        "summary": (
            f"{best_city} has the cleanest air among compared cities (AQI: {valid_cities[0]['aqi']}), "
            f"while {worst_city} recorded highest pollution (AQI: {valid_cities[-1]['aqi']})."
            if len(valid_cities) >= 2
            else "Official comparisons are limited by current government station reporting status."
        ),
        "cities": comparison_results
    }


@router.post("/areas")
async def compare_areas_pollution(payload: dict = Body(...)):
    """
    3. Multiple Area Comparison Within a City:
    Associates each selected locality with its nearest government monitoring station.
    Calculates distance in km and clearly reports if reliable direct measurements are unavailable.
    """
    city_name = payload.get("city_name", "")
    areas = payload.get("areas", [])

    if not city_name or not areas:
        raise HTTPException(status_code=400, detail="city_name and list of areas required")

    # Fetch all monitoring stations for this city
    records = await fetch_cpcb_live_data(city_filter=city_name)
    city_data = process_cpcb_city_records(records, city_name)
    stations = city_data.get("stations", [])

    results = []
    for area in areas:
        name = area.get("name", "Unknown Area")
        lat = area.get("lat")
        lon = area.get("lon")

        if lat is not None and lon is not None and stations:
            matched = find_nearest_station(name, float(lat), float(lon), stations)
            results.append(matched)
        else:
            results.append({
                "locality": name,
                "has_nearby_station": False,
                "message": "Reliable direct government monitoring measurements are unavailable for this locality.",
                "station": None,
                "distance_km": None
            })

    return {
        "city": city_name,
        "source": "Central Pollution Control Board (CPCB) - data.gov.in",
        "total_areas": len(results),
        "results": results
    }

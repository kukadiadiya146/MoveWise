from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.database import get_db, rows_to_dicts
from typing import Optional

router = APIRouter()

CITIES = [
    {"id": "ahmedabad",  "name": "Ahmedabad",  "crime_prefix": "Ahmedabad"},
    {"id": "bengaluru",  "name": "Bengaluru",  "crime_prefix": "Bengaluru"},
    {"id": "delhi",      "name": "Delhi",      "crime_prefix": "Delhi"},
    {"id": "pune",       "name": "Pune",       "crime_prefix": "Pune"},
    {"id": "hyderabad",  "name": "Hyderabad",  "crime_prefix": "Hyderabad"},
    {"id": "chennai",    "name": "Chennai",    "crime_prefix": "Chennai"},
    {"id": "jaipur",     "name": "Jaipur",     "crime_prefix": "Jaipur"},
    {"id": "surat",      "name": "Surat",      "crime_prefix": "Surat"},
    {"id": "indore",     "name": "Indore",     "crime_prefix": "Indore"},
    {"id": "coimbatore", "name": "Coimbatore", "crime_prefix": "Coimbatore"},
    {"id": "ghaziabad",  "name": "Ghaziabad",  "crime_prefix": "Ghaziabad"},
]


class RecommendRequest(BaseModel):
    safety_weight: float = 0.4
    transport_weight: float = 0.3
    healthcare_weight: float = 0.3
    cities: Optional[list[str]] = None


def _fetch_counts(cursor, cities_subset):
    transport, health, crime = {}, {}, {}
    for c in cities_subset:
        try:
            cursor.execute("SELECT COUNT(*) FROM Transportation WHERE City = ?", c["name"])
            transport[c["id"]] = cursor.fetchone()[0]
        except Exception:
            transport[c["id"]] = 0
        try:
            cursor.execute("SELECT COUNT(*) FROM HealthCare WHERE City = ?", c["name"])
            health[c["id"]] = cursor.fetchone()[0]
        except Exception:
            health[c["id"]] = 0
        try:
            # Sum Total_Violent_Crimes across all years for this city
            cursor.execute(
                "SELECT SUM(Total_Violent_Crimes) FROM Crime WHERE City LIKE ?",
                f"{c['crime_prefix']}%"
            )
            result = cursor.fetchone()[0]
            crime[c["id"]] = int(result) if result else 0
        except Exception:
            crime[c["id"]] = 0
    return transport, health, crime


@router.post("/cities")
def recommend_cities(req: RecommendRequest, conn=Depends(get_db)):
    """Rank cities by weighted score. Weights are normalised to sum to 1."""
    total_w = req.safety_weight + req.transport_weight + req.healthcare_weight
    ws = req.safety_weight / total_w
    wt = req.transport_weight / total_w
    wh = req.healthcare_weight / total_w

    target_ids = req.cities if req.cities else [c["id"] for c in CITIES]
    cities_subset = [c for c in CITIES if c["id"] in target_ids]

    cursor = conn.cursor()
    transport_counts, health_counts, crime_totals = _fetch_counts(cursor, cities_subset)

    max_t = max(transport_counts.values()) or 1
    max_h = max(health_counts.values()) or 1
    max_c = max(crime_totals.values()) or 1

    results = []
    for c in cities_subset:
        t_score = round((transport_counts[c["id"]] / max_t) * 100, 1)
        h_score = round((health_counts[c["id"]] / max_h) * 100, 1)
        # Safety is inverse of crime: more crime → lower safety
        safety = round((1 - crime_totals[c["id"]] / max_c) * 100, 1) if max_c else 50.0
        overall = round(ws * safety + wt * t_score + wh * h_score, 1)

        results.append({
            "city_id": c["id"],
            "city_name": c["name"],
            "scores": {
                "safety": safety,
                "transport": t_score,
                "healthcare": h_score,
                "overall": overall,
            },
            "data_counts": {
                "crime_records": crime_totals[c["id"]],
                "transport_stops": transport_counts[c["id"]],
                "healthcare_facilities": health_counts[c["id"]],
            },
        })

    results.sort(key=lambda x: x["scores"]["overall"], reverse=True)
    for i, r in enumerate(results):
        r["rank"] = i + 1

    return {"weights": {"safety": ws, "transport": wt, "healthcare": wh}, "results": results}


@router.get("/compare")
def compare_cities(city_ids: str, conn=Depends(get_db)):
    """Compare comma-separated city IDs e.g. ?city_ids=ahmedabad,pune,delhi"""
    ids = [x.strip() for x in city_ids.split(",")]
    return recommend_cities(RecommendRequest(cities=ids), conn=conn)

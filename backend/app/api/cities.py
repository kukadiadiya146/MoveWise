from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db, rows_to_dicts

router = APIRouter()

# Cities with their display name and the Crime table prefix (City column has "Name (State)" format)
CITIES = [
    {"id": "ahmedabad",  "name": "Ahmedabad",  "state": "Gujarat",         "crime_prefix": "Ahmedabad",  "lat": 23.0225, "lon": 72.5714},
    {"id": "bengaluru",  "name": "Bengaluru",  "state": "Karnataka",       "crime_prefix": "Bengaluru",  "lat": 12.9716, "lon": 77.5946},
    {"id": "delhi",      "name": "Delhi",      "state": "Delhi",           "crime_prefix": "Delhi",      "lat": 28.6139, "lon": 77.2090},
    {"id": "pune",       "name": "Pune",       "state": "Maharashtra",     "crime_prefix": "Pune",       "lat": 18.5204, "lon": 73.8567},
    {"id": "hyderabad",  "name": "Hyderabad",  "state": "Telangana",       "crime_prefix": "Hyderabad",  "lat": 17.3850, "lon": 78.4867},
    {"id": "chennai",    "name": "Chennai",    "state": "Tamil Nadu",      "crime_prefix": "Chennai",    "lat": 13.0827, "lon": 80.2707},
    {"id": "jaipur",     "name": "Jaipur",     "state": "Rajasthan",       "crime_prefix": "Jaipur",     "lat": 26.9124, "lon": 75.7873},
    {"id": "surat",      "name": "Surat",      "state": "Gujarat",         "crime_prefix": "Surat",      "lat": 21.1702, "lon": 72.8311},
    {"id": "indore",     "name": "Indore",     "state": "Madhya Pradesh",  "crime_prefix": "Indore",     "lat": 22.7196, "lon": 75.8577},
    {"id": "coimbatore", "name": "Coimbatore", "state": "Tamil Nadu",      "crime_prefix": "Coimbatore", "lat": 11.0168, "lon": 76.9558},
    {"id": "ghaziabad",  "name": "Ghaziabad",  "state": "Uttar Pradesh",   "crime_prefix": "Ghaziabad",  "lat": 28.6692, "lon": 77.4538},
]


def get_city_crime_count(cursor, crime_prefix: str) -> int:
    """Crime table stores city as 'Name (State)' — match by LIKE."""
    try:
        cursor.execute(
            "SELECT SUM(Total_Violent_Crimes) FROM Crime WHERE City LIKE ?",
            f"{crime_prefix}%"
        )
        result = cursor.fetchone()[0]
        return int(result) if result else 0
    except Exception:
        return 0


def get_city_crime_records(cursor, crime_prefix: str) -> int:
    """Count rows in Crime table for this city."""
    try:
        cursor.execute("SELECT COUNT(*) FROM Crime WHERE City LIKE ?", f"{crime_prefix}%")
        return cursor.fetchone()[0]
    except Exception:
        return 0


@router.get("/")
def list_cities():
    """Return all available cities."""
    return {"cities": CITIES, "total": len(CITIES)}


@router.get("/{city_id}")
def get_city(city_id: str, conn=Depends(get_db)):
    """Return a city's summary stats from all three tables."""
    city = next((c for c in CITIES if c["id"] == city_id), None)
    if not city:
        raise HTTPException(status_code=404, detail="City not found")
    cursor = conn.cursor()

    crime_count = get_city_crime_records(cursor, city["crime_prefix"])

    try:
        cursor.execute("SELECT COUNT(*) FROM HealthCare WHERE City = ?", city["name"])
        health_count = cursor.fetchone()[0]
    except Exception:
        health_count = 0

    try:
        cursor.execute("SELECT COUNT(*) FROM Transportation WHERE City = ?", city["name"])
        transport_count = cursor.fetchone()[0]
    except Exception:
        transport_count = 0

    return {
        **{k: v for k, v in city.items() if k != "crime_prefix"},
        "crime_records": crime_count,
        "healthcare_facilities": health_count,
        "transport_stops": transport_count,
    }


@router.get("/{city_id}/summary")
def get_city_summary(city_id: str, conn=Depends(get_db)):
    """Get scored summary for a city."""
    city = next((c for c in CITIES if c["id"] == city_id), None)
    if not city:
        raise HTTPException(status_code=404, detail="City not found")
    cursor = conn.cursor()

    # Collect counts for all cities to normalise
    transport_counts, health_counts, crime_totals = {}, {}, {}
    for c in CITIES:
        try:
            cursor.execute("SELECT COUNT(*) FROM Transportation WHERE City = ?", c["name"])
            transport_counts[c["id"]] = cursor.fetchone()[0]
        except Exception:
            transport_counts[c["id"]] = 0
        try:
            cursor.execute("SELECT COUNT(*) FROM HealthCare WHERE City = ?", c["name"])
            health_counts[c["id"]] = cursor.fetchone()[0]
        except Exception:
            health_counts[c["id"]] = 0
        crime_totals[c["id"]] = get_city_crime_count(cursor, c["crime_prefix"])

    max_t = max(transport_counts.values()) or 1
    max_h = max(health_counts.values()) or 1
    max_c = max(crime_totals.values()) or 1

    t_score = round((transport_counts.get(city_id, 0) / max_t) * 100, 1)
    h_score = round((health_counts.get(city_id, 0) / max_h) * 100, 1)
    c_val = crime_totals.get(city_id, 0)
    safety_score = round((1 - c_val / max_c) * 100, 1)
    overall = round(safety_score * 0.4 + t_score * 0.3 + h_score * 0.3, 1)

    return {
        "city": {k: v for k, v in city.items() if k != "crime_prefix"},
        "scores": {
            "safety": safety_score,
            "transport": t_score,
            "healthcare": h_score,
            "overall": overall,
        },
        "data_counts": {
            "crime_records": get_city_crime_records(cursor, city["crime_prefix"]),
            "total_violent_crimes": c_val,
            "transport_stops": transport_counts.get(city_id, 0),
            "healthcare_facilities": health_counts.get(city_id, 0),
        }
    }

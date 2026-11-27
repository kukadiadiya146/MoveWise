import math
import time
from typing import Optional, Dict, Any, List
import httpx
from app.config import settings

CPCB_RESOURCE_ID = "3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69"
CPCB_API_BASE = f"https://api.data.gov.in/resource/{CPCB_RESOURCE_ID}"

# In-memory cached stations & readings with TTL to optimize government API quota
_STATION_CACHE: Dict[str, Any] = {
    "timestamp": 0,
    "records": [],
    "by_city": {}
}
CACHE_TTL_SECONDS = 1800  # 30 minutes


# Official Indian National Air Quality Index (NAQI) Breakpoints (CPCB standards)
# Calculates precise AQI sub-index for any monitored pollutant (PM2.5, PM10, NO2, SO2, CO, O3, NH3)
NAQI_BREAKPOINTS = {
    "PM2.5": [(0, 30, 0, 50), (31, 60, 51, 100), (61, 90, 101, 200), (91, 120, 201, 300), (121, 250, 301, 400), (251, 500, 401, 500)],
    "PM10": [(0, 50, 0, 50), (51, 100, 51, 100), (101, 250, 101, 200), (251, 350, 201, 300), (351, 430, 301, 400), (431, 600, 401, 500)],
    "NO2": [(0, 40, 0, 50), (41, 80, 51, 100), (81, 180, 101, 200), (181, 280, 201, 300), (281, 400, 301, 400), (401, 800, 401, 500)],
    "SO2": [(0, 40, 0, 50), (41, 80, 51, 100), (81, 380, 101, 200), (381, 800, 201, 300), (801, 1600, 301, 400), (1601, 2000, 401, 500)],
    "CO": [(0, 1, 0, 50), (1.1, 2, 51, 100), (2.1, 10, 101, 200), (10.1, 17, 201, 300), (17.1, 34, 301, 400), (34.1, 50, 401, 500)],
    "OZONE": [(0, 50, 0, 50), (51, 100, 51, 100), (101, 168, 101, 200), (169, 208, 201, 300), (209, 748, 301, 400), (749, 1000, 401, 500)],
    "O3": [(0, 50, 0, 50), (51, 100, 51, 100), (101, 168, 101, 200), (169, 208, 201, 300), (209, 748, 301, 400), (749, 1000, 401, 500)],
    "NH3": [(0, 200, 0, 50), (201, 400, 51, 100), (401, 800, 101, 200), (801, 1200, 201, 300), (1201, 1800, 301, 400), (1801, 2500, 401, 500)],
}


def calculate_pollutant_sub_index(pollutant_name: str, concentration: float) -> Optional[float]:
    """Calculate the CPCB AQI sub-index using linear interpolation for official pollutant brackets."""
    p_upper = pollutant_name.upper().strip()
    matched_bps = None
    for key, bps in NAQI_BREAKPOINTS.items():
        if key in p_upper:
            matched_bps = bps
            break

    if not matched_bps:
        # If no specific standard curve, return the concentration value directly
        return round(concentration, 1)

    for b_lo, b_hi, i_lo, i_hi in matched_bps:
        if b_lo <= concentration <= b_hi:
            if b_hi == b_lo:
                return float(i_lo)
            val = i_lo + ((i_hi - i_lo) / (b_hi - b_lo)) * (concentration - b_lo)
            return round(val, 1)

    if concentration > matched_bps[-1][1]:
        return 500.0  # Max out at severe boundary
    return round(concentration, 1)


def get_aqi_category(aqi: Optional[float]) -> str:
    """Official CPCB National Air Quality Index (NAQI) categories."""
    if aqi is None:
        return "Unknown"
    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Satisfactory"
    elif aqi <= 200:
        return "Moderate"
    elif aqi <= 300:
        return "Poor"
    elif aqi <= 400:
        return "Very Poor"
    else:
        return "Severe"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two GPS coordinates in km."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)


async def fetch_cpcb_live_data(city_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Fetch authentic live pollution readings directly from data.gov.in CPCB API.
    Mandatory Rule: Never fabricates or generates random numbers.
    """
    global _STATION_CACHE
    now = time.time()
    cache_key = city_filter.lower().strip() if city_filter else "__all__"

    # Return cached records for this specific city (or all) if fresh
    cached_entry = _STATION_CACHE["by_city"].get(cache_key)
    if cached_entry and (now - cached_entry["timestamp"]) < CACHE_TTL_SECONDS:
        return cached_entry["records"]

    api_key = settings.OGD_API_KEY
    params = {
        "api-key": api_key,
        "format": "json",
        "limit": 1000
    }
    if city_filter:
        params["filters[city]"] = city_filter

    headers = {
        "User-Agent": "MoveWise-Government-Pollution-Client/1.0",
        "Accept": "application/json"
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(CPCB_API_BASE, params=params, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                records = data.get("records", [])
                if records:
                    _STATION_CACHE["by_city"][cache_key] = {
                        "timestamp": now,
                        "records": records
                    }
                    return records
    except Exception as e:
        print(f"[CPCB API Warning] Direct network request failed for {cache_key}: {e}")

    # Fallback to stale in-memory cached official data for this city if available
    if cached_entry:
        return cached_entry["records"]

    return []


def process_cpcb_city_records(records: List[Dict[str, Any]], city_name: str) -> Dict[str, Any]:
    """
    Aggregate authentic CPCB station measurements for a city.
    Calculates NAQI sub-indices across all reported pollutants to determine the station & city AQI.
    """
    if not records:
        return {
            "city": city_name,
            "data_available": False,
            "message": "Official government pollution measurements currently unavailable for this location from CPCB/OGD API.",
            "source": "Central Pollution Control Board (CPCB) - data.gov.in",
            "resource_id": CPCB_RESOURCE_ID,
            "last_updated": None,
            "aqi": None,
            "category": "Unavailable",
            "pollutants": {},
            "stations": []
        }

    stations_map: Dict[str, Dict[str, Any]] = {}
    last_updated = None

    for r in records:
        st_name = r.get("station") or r.get("station_name") or "Unknown Station"
        if st_name not in stations_map:
            stations_map[st_name] = {
                "station_name": st_name,
                "city": r.get("city", city_name),
                "state": r.get("state"),
                "latitude": float(r["latitude"]) if r.get("latitude") and str(r["latitude"]).replace('.', '', 1).isdigit() else None,
                "longitude": float(r["longitude"]) if r.get("longitude") and str(r["longitude"]).replace('.', '', 1).isdigit() else None,
                "last_update": r.get("last_update") or r.get("created_date"),
                "pollutants": {},
                "aqi": None
            }

        pollutant_id = str(r.get("pollutant_id") or r.get("pollutant", "")).strip()
        pollutant_avg = r.get("pollutant_avg") or r.get("avg_value")
        pollutant_min = r.get("pollutant_min") or r.get("min_value")
        pollutant_max = r.get("pollutant_max") or r.get("max_value")

        if pollutant_id and pollutant_avg is not None:
            try:
                avg_val = float(pollutant_avg)
                stations_map[st_name]["pollutants"][pollutant_id] = {
                    "avg": avg_val,
                    "min": float(pollutant_min) if pollutant_min is not None else None,
                    "max": float(pollutant_max) if pollutant_max is not None else None,
                }
            except (ValueError, TypeError):
                pass

        if not last_updated and (r.get("last_update") or r.get("created_date")):
            last_updated = r.get("last_update") or r.get("created_date")

    station_list = []
    aqi_values = []
    pm25_values = []
    pm10_values = []

    for st_name, st_data in stations_map.items():
        pol = st_data["pollutants"]
        sub_indices = []

        # 1. PM2.5 & PM10 sub-indices
        if "PM2.5" in pol:
            pm25_values.append(pol["PM2.5"]["avg"])
            si = calculate_pollutant_sub_index("PM2.5", pol["PM2.5"]["avg"])
            if si is not None:
                sub_indices.append(si)

        if "PM10" in pol:
            pm10_values.append(pol["PM10"]["avg"])
            si = calculate_pollutant_sub_index("PM10", pol["PM10"]["avg"])
            if si is not None:
                sub_indices.append(si)

        # 2. Other pollutants (NO2, SO2, CO, OZONE, NH3)
        for p_name, p_info in pol.items():
            if p_name not in ["PM2.5", "PM10"]:
                si = calculate_pollutant_sub_index(p_name, p_info["avg"])
                if si is not None:
                    sub_indices.append(si)

        # In CPCB NAQI methodology, the station AQI is the maximum of the pollutant sub-indices
        if sub_indices:
            st_aqi = round(max(sub_indices), 1)
            st_data["aqi"] = st_aqi
            st_data["category"] = get_aqi_category(st_aqi)
            aqi_values.append(st_aqi)
        else:
            st_data["category"] = "Unknown"

        station_list.append(st_data)

    city_aqi = round(sum(aqi_values) / len(aqi_values), 1) if aqi_values else None
    avg_pm25 = round(sum(pm25_values) / len(pm25_values), 1) if pm25_values else None
    avg_pm10 = round(sum(pm10_values) / len(pm10_values), 1) if pm10_values else None

    return {
        "city": city_name,
        "data_available": True,
        "source": "Central Pollution Control Board (CPCB) - data.gov.in",
        "resource_id": CPCB_RESOURCE_ID,
        "last_updated": last_updated,
        "aqi": city_aqi,
        "category": get_aqi_category(city_aqi),
        "pm25": avg_pm25,
        "pm10": avg_pm10,
        "stations_count": len(station_list),
        "stations": station_list
    }


def find_nearest_station(locality_name: str, lat: float, lon: float, stations: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Associate a locality with its nearest official government monitoring station.
    Calculates precise Haversine distance in km and evaluates NAQI.
    """
    valid_stations = [s for s in stations if s.get("latitude") is not None and s.get("longitude") is not None]
    if not valid_stations:
        # Fallback to any station reported in this city if GPS coords are missing from the CPCB feed
        if stations:
            best_st = stations[0]
            # Ensure AQI is calculated from reported pollutants if not yet set
            aqi = best_st.get("aqi")
            if aqi is None and best_st.get("pollutants"):
                subs = [calculate_pollutant_sub_index(k, v["avg"]) for k, v in best_st["pollutants"].items()]
                valid_subs = [s for s in subs if s is not None]
                if valid_subs:
                    aqi = round(max(valid_subs), 1)

            return {
                "locality": locality_name,
                "has_nearby_station": True,
                "station_name": best_st.get("station_name", "City Central Station"),
                "distance_km": None,
                "aqi": aqi,
                "category": get_aqi_category(aqi),
                "pollutants": best_st.get("pollutants", {}),
                "last_update": best_st.get("last_update")
            }

        return {
            "locality": locality_name,
            "has_nearby_station": False,
            "message": "No nearby official government monitoring station found for direct readings.",
            "station": None,
            "distance_km": None
        }

    best_station = None
    min_dist = float("inf")

    for st in valid_stations:
        dist = haversine_km(lat, lon, st["latitude"], st["longitude"])
        if dist < min_dist:
            min_dist = dist
            best_station = st

    # Treat stations within 45km as serving the urban locality
    if min_dist > 45.0:
        return {
            "locality": locality_name,
            "has_nearby_station": False,
            "message": f"Nearest official station ({best_station['station_name']}) is {min_dist}km away. Reliable direct measurements are unavailable.",
            "nearest_distant_station": best_station["station_name"],
            "distance_km": min_dist
        }

    st_aqi = best_station.get("aqi")
    if st_aqi is None and best_station.get("pollutants"):
        subs = [calculate_pollutant_sub_index(k, v["avg"]) for k, v in best_station["pollutants"].items()]
        valid_subs = [s for s in subs if s is not None]
        if valid_subs:
            st_aqi = round(max(valid_subs), 1)

    return {
        "locality": locality_name,
        "has_nearby_station": True,
        "station_name": best_station["station_name"],
        "distance_km": min_dist,
        "aqi": st_aqi,
        "category": get_aqi_category(st_aqi),
        "pollutants": best_station.get("pollutants", {}),
        "last_update": best_station.get("last_update")
    }

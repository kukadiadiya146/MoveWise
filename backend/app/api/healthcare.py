from fastapi import APIRouter, Depends, Query
from app.database import get_db, rows_to_dicts

router = APIRouter()


@router.get("/")
def get_healthcare_data(
    city: str = Query(None),
    amenity: str = Query(None),
    limit: int = Query(100, le=1000),
    offset: int = Query(0),
    conn=Depends(get_db),
):
    """Get healthcare facilities."""
    cursor = conn.cursor()
    conditions, params = [], []
    if city:
        conditions.append("City = ?")
        params.append(city)
    if amenity:
        conditions.append("amenity = ?")
        params.append(amenity)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    cursor.execute(
        f"SELECT * FROM HealthCare{where} ORDER BY id OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        *params, offset, limit
    )
    data = rows_to_dicts(cursor)
    cursor.execute(f"SELECT COUNT(*) FROM HealthCare{where}", *params)
    total = cursor.fetchone()[0]
    return {"data": data, "total": total, "limit": limit, "offset": offset}


@router.get("/stats")
def get_healthcare_stats(conn=Depends(get_db)):
    """Healthcare facility counts by city and amenity type."""
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT City, amenity, COUNT(*) as count
            FROM HealthCare
            GROUP BY City, amenity
            ORDER BY City, count DESC
        """)
        by_type = rows_to_dicts(cursor)
        cursor.execute("""
            SELECT City, COUNT(*) as total
            FROM HealthCare
            GROUP BY City
            ORDER BY total DESC
        """)
        totals = rows_to_dicts(cursor)
        return {"by_city_and_type": by_type, "totals_by_city": totals}
    except Exception as e:
        return {"error": str(e)}


@router.get("/map-points")
def get_healthcare_map_points(city: str = Query(...), conn=Depends(get_db)):
    """Lat/lon points for Leaflet map."""
    cursor = conn.cursor()
    # Use actual column names from DB (underscores, not colons)
    cursor.execute(
        """SELECT id, name, lat, lon, amenity, healthcare, emergency
           FROM HealthCare
           WHERE City = ? AND lat IS NOT NULL AND lon IS NOT NULL""",
        city
    )
    data = rows_to_dicts(cursor)
    return {"city": city, "points": data, "count": len(data)}

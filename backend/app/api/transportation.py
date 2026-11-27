from fastapi import APIRouter, Depends, Query
from app.database import get_db, rows_to_dicts

router = APIRouter()


@router.get("/")
def get_transportation_data(
    city: str = Query(None),
    transport_type: str = Query(None, description="bus | metro | railway"),
    limit: int = Query(100, le=1000),
    offset: int = Query(0),
    conn=Depends(get_db),
):
    """Get transportation stops."""
    cursor = conn.cursor()
    conditions, params = [], []
    if city:
        conditions.append("City = ?")
        params.append(city)
    if transport_type == "bus":
        conditions.append("bus = 'yes'")
    elif transport_type == "metro":
        conditions.append("subway = 'yes'")
    elif transport_type == "railway":
        conditions.append("railway IS NOT NULL AND railway != ''")

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    cursor.execute(
        f"SELECT * FROM Transportation{where} ORDER BY id OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        *params, offset, limit
    )
    data = rows_to_dicts(cursor)
    cursor.execute(f"SELECT COUNT(*) FROM Transportation{where}", *params)
    total = cursor.fetchone()[0]
    return {"data": data, "total": total, "limit": limit, "offset": offset}


@router.get("/stats")
def get_transport_stats(conn=Depends(get_db)):
    """Transport stats grouped by city."""
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT
                City,
                COUNT(*) as total_stops,
                SUM(CASE WHEN bus = 'yes' THEN 1 ELSE 0 END) as bus_stops,
                SUM(CASE WHEN subway = 'yes' THEN 1 ELSE 0 END) as metro_stops,
                SUM(CASE WHEN railway IS NOT NULL AND railway != '' THEN 1 ELSE 0 END) as railway_stops
            FROM Transportation
            GROUP BY City
            ORDER BY total_stops DESC
        """)
        return {"stats": rows_to_dicts(cursor)}
    except Exception as e:
        return {"stats": [], "error": str(e)}


@router.get("/map-points")
def get_transport_map_points(city: str = Query(...), conn=Depends(get_db)):
    """Lat/lon points for Leaflet map."""
    cursor = conn.cursor()
    cursor.execute(
        """SELECT id, name, lat, lon, public_transport, railway, bus, subway, network, operator
           FROM Transportation
           WHERE City = ? AND lat IS NOT NULL AND lon IS NOT NULL""",
        city
    )
    data = rows_to_dicts(cursor)
    return {"city": city, "points": data, "count": len(data)}

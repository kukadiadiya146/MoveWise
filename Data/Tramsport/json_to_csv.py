import json
import csv

# ==============================
# INPUT AND OUTPUT FILES
# ==============================

input_file = r"E:\CLG\MU\SY_2\Migtaters\Data\Tramsport\Patna.json"
output_file = "Ahmedabad.csv"
city_name = "Patna"

# ==============================
# COLUMNS FROM YOUR OVERPASS QUERY
# ==============================

headers = [
    "type",
    "id",
    "lat",
    "lon",
    "name",
    "public_transport",
    "railway",
    "station",
    "subway",
    "bus",
    "route",
    "network",
    "operator",
    "addr:city"
]

# ==============================
# READ JSON
# ==============================

with open(input_file, "r", encoding="utf-8") as f:
    data = json.load(f)

elements = data.get("elements", [])

# ==============================
# CONVERT JSON TO CSV ROWS
# ==============================

rows = []

for element in elements:

    tags = element.get("tags", {})

    # Coordinates: nodes use lat/lon directly;
    # ways/relations may use center coordinates.
    lat = element.get("lat")
    lon = element.get("lon")

    if lat is None or lon is None:
        center = element.get("center", {})
        lat = center.get("lat")
        lon = center.get("lon")

    row = {
        "type": element.get("type", ""),
        "id": element.get("id", ""),
        "lat": lat if lat is not None else "",
        "lon": lon if lon is not None else "",
    }



    # Extract only the tags requested in your query
    for column in headers[4:]:
        if column == "addr:city":
            row[column] = city_name
        else:
            row[column] = tags.get(column, "")

    rows.append(row)

# ==============================
# WRITE CSV
# ==============================

with open(output_file, "a", newline="", encoding="utf-8-sig") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=headers
    )

    writer.writeheader()
    writer.writerows(rows)

# ==============================
# COMPLETION MESSAGE
# ==============================

print("================================")
print("JSON TO CSV CONVERSION COMPLETE")
print("================================")
print(f"Total records: {len(rows)}")
print(f"Output file: {output_file}")
print("================================")

import json
import csv
import os

input_file = r"E:\CLG\MU\SY_2\Migtaters\Data\HealthCare\Surat.json"
output_file = r"E:\CLG\MU\SY_2\Migtaters\Data\HealthCare\HealthCare.csv"

city_name = "Surat"

headers = [
    "type",
    "id",
    "lat",
    "lon",
    "name",
    "name:en",
    "amenity",
    "healthcare",
    "healthcare:speciality",
    "health_facility:type",
    "emergency",
    "operator",
    "operator:type",
    "opening_hours",
    "phone",
    "website",
    "wheelchair",
    "City"
]

# Read JSON file
with open(input_file, "r", encoding="utf-8") as f:
    data = json.load(f)

elements = data.get("elements", [])

rows = []

for element in elements:

    tags = element.get("tags", {})

    # Get coordinates
    lat = element.get("lat", "")
    lon = element.get("lon", "")

    # Ways and relations
    if lat == "" or lon == "":
        center = element.get("center", {})
        lat = center.get("lat", "")
        lon = center.get("lon", "")

    # Create row
    row = {
        "type": element.get("type", ""),
        "id": element.get("id", ""),
        "lat": lat,
        "lon": lon,
        "City": city_name
    }

    # Extract only required tags
    for column in headers[4:-1]:
        row[column] = tags.get(column, "")

    rows.append(row)

# Check existing CSV
file_exists = os.path.exists(output_file)

# Append to CSV without deleting previous records
with open(output_file, "a", newline="", encoding="utf-8-sig") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=headers,
        extrasaction="ignore"
    )

    # Write header only for a new/empty file
    if not file_exists or os.path.getsize(output_file) == 0:
        writer.writeheader()

    writer.writerows(rows)

print("SUCCESS!")
print("Total records stored:", len(rows))
print("Total columns:", len(headers))
print("CSV saved at:", output_file)
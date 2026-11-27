
import json
import csv
import os
from pathlib import Path

# ==================================
# INPUT AND OUTPUT FILES
# ==================================

# Folder containing all JSON files
input_folder = Path(
    r"E:\CLG\MU\SY_2\Migtaters\Data\HealthCare"
)

# All data will be stored in this same CSV file
output_file = input_folder / "HealthCare.csv"

# ==================================
# COLUMNS FROM YOUR OVERPASS QUERY
# ==================================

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

# ==================================
# FIND ALL JSON FILES
# ==================================

json_files = list(input_folder.glob("*.json"))

if not json_files:
    print("No JSON files found in the folder.")

# ==================================
# CHECK EXISTING CSV
# ==================================

file_exists = os.path.exists(output_file)

# Write header only if the file is new or empty
write_header = (
    not file_exists or os.path.getsize(output_file) == 0
)

# ==================================
# PROCESS ALL JSON FILES
# ==================================

total_records = 0
processed_files = 0

# Append mode preserves existing CSV data
with open(
    output_file,
    "a",
    newline="",
    encoding="utf-8-sig"
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=headers,
        extrasaction="ignore"
    )

    # Write header only once
    if write_header:
        writer.writeheader()

    # Process each JSON file
    for input_file in json_files:

        # City name from JSON filename
        city_name = input_file.stem

        print("\nProcessing:", input_file.name)
        print("City:", city_name)

        try:

            # ==================================
            # READ JSON
            # ==================================

            with open(
                input_file,
                "r",
                encoding="utf-8"
            ) as json_file:

                data = json.load(json_file)

            elements = data.get("elements", [])

            rows = []

            # ==================================
            # CONVERT JSON TO CSV ROWS
            # ==================================

            for element in elements:

                tags = element.get("tags", {})

                # Get coordinates
                lat = element.get("lat", "")
                lon = element.get("lon", "")

                # Ways and relations may have center coordinates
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

            # ==================================
            # APPEND DATA TO SAME CSV
            # ==================================

            writer.writerows(rows)

            total_records += len(rows)
            processed_files += 1

            print("Records added:", len(rows))

        except (json.JSONDecodeError, OSError, AttributeError) as e:

            print("Error processing", input_file.name)
            print(e)

# ==================================
# COMPLETION MESSAGE
# ==================================

print("\n================================")
print("HEALTHCARE JSON TO CSV COMPLETE")
print("================================")
print("JSON files found:", len(json_files))
print("JSON files processed:", processed_files)
print("Total records added:", total_records)
print("Total columns:", len(headers))
print("CSV saved at:", output_file)
print("================================")

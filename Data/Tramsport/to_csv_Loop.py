
import json
import csv
from pathlib import Path

# ==================================
# INPUT AND OUTPUT FILES
# ==================================

# Folder containing all JSON files
input_folder = Path(
    r"E:\CLG\MU\SY_2\Migtaters\Data\Tramsport"
)

# All JSON data will be added to this same CSV file
output_file = input_folder / "Transportation.csv"

# ==================================
# COLUMNS FROM YOUR OVERPASS QUERY
# ==================================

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

# ==================================
# FIND ALL JSON FILES
# ==================================

json_files = list(input_folder.glob("*.json"))

if not json_files:
    print("No JSON files found in the folder.")

# ==================================
# READ AND PROCESS ALL JSON FILES
# ==================================

total_records = 0
processed_files = 0

# Check whether the output CSV already exists
file_exists = output_file.exists()

# Check whether the CSV already contains data
write_header = (
    not file_exists or output_file.stat().st_size == 0
)

# Append mode keeps the existing CSV data
with open(
    output_file,
    "a",
    newline="",
    encoding="utf-8-sig"
) as csv_file:

    writer = csv.DictWriter(
        csv_file,
        fieldnames=headers
    )

    # Write the header only if the file is new or empty
    if write_header:
        writer.writeheader()

    # Process every JSON file
    for input_file in json_files:

        # City name from the JSON filename
        city_name = input_file.stem

        print(f"\nProcessing: {input_file.name}")
        print(f"City: {city_name}")

        try:

            # ==================================
            # READ JSON
            # ==================================

            with open(
                input_file,
                "r",
                encoding="utf-8"
            ) as f:

                data = json.load(f)

            elements = data.get("elements", [])

            rows = []

            # ==================================
            # CONVERT JSON TO CSV ROWS
            # ==================================

            for element in elements:

                tags = element.get("tags", {})

                # Coordinates:
                # Nodes use lat/lon directly.
                # Ways and relations may use center coordinates.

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
                    "lon": lon if lon is not None else ""
                }

                # Extract requested tags
                for column in headers[4:]:

                    if column == "addr:city":

                        # City name from JSON filename
                        row[column] = city_name

                    else:

                        row[column] = tags.get(column, "")

                rows.append(row)

            # ==================================
            # APPEND DATA TO SAME CSV
            # ==================================

            writer.writerows(rows)

            total_records += len(rows)
            processed_files += 1

            print(f"Records added: {len(rows)}")

        except (json.JSONDecodeError, OSError, AttributeError) as e:

            print(f"Error processing {input_file.name}: {e}")

# ==================================
# COMPLETION MESSAGE
# ==================================

print("\n================================")
print("JSON TO CSV CONVERSION COMPLETE")
print("================================")
print(f"JSON files found: {len(json_files)}")
print(f"JSON files processed: {processed_files}")
print(f"Total records added: {total_records}")
print(f"Output file: {output_file}")
print("================================")

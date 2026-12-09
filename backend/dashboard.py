
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from pathlib import Path
import csv
import html

# --------------------------------------------------
# 1. CREATE FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(title="REFLEX AI Dashboard")

# --------------------------------------------------
# 2. PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

LOG_PATH = BASE_DIR / "results" / "vehicle_event_log.csv"
VIDEO_PATH = BASE_DIR / "results" / "yolo_detected_video_h264.mp4"


# --------------------------------------------------
# 3. READ VEHICLE DATA FROM CSV
# --------------------------------------------------

def get_vehicle_data():

    if not LOG_PATH.exists():
        return []

    with open(LOG_PATH, "r", newline="", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        return list(reader)


# --------------------------------------------------
# 4. DASHBOARD HOMEPAGE
# --------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def dashboard():

    vehicles = get_vehicle_data()

    # Count unique tracked vehicles
    unique_vehicles = {}

    for vehicle in vehicles:

        vehicle_id = vehicle.get("Vehicle ID", "")

        if vehicle_id:
            unique_vehicles[vehicle_id] = vehicle.get(
                "Vehicle Type", "Unknown"
            )

    total_vehicles = len(unique_vehicles)

    # Count vehicles by type
    vehicle_counts = {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0
    }

    for vehicle_type in unique_vehicles.values():

        if vehicle_type in vehicle_counts:
            vehicle_counts[vehicle_type] += 1

    # Create HTML table rows
    table_rows = ""

    for vehicle in vehicles:

        frame = html.escape(vehicle.get("Frame", ""))
        timestamp = html.escape(vehicle.get("Timestamp (sec)", ""))
        vehicle_id = html.escape(vehicle.get("Vehicle ID", ""))
        vehicle_type = html.escape(vehicle.get("Vehicle Type", ""))
        direction = html.escape(vehicle.get("Direction", ""))
        speed = html.escape(vehicle.get("Approx Speed (km/h)", ""))

        table_rows += f"""
        <tr>
            <td>{frame}</td>
            <td>{timestamp}</td>
            <td>{vehicle_id}</td>
            <td>{vehicle_type}</td>
            <td>{direction}</td>
            <td>{speed}</td>
        </tr>
        """

    if not table_rows:
        table_rows = """
        <tr>
            <td colspan="6">No vehicle records found. Run detector.py first.</td>
        </tr>
        """

    # --------------------------------------------------
    # 5. CREATE DASHBOARD HTML
    # --------------------------------------------------

    video_section = """
        <video controls width="100%">
            <source src="/video" type="video/mp4">
            Your browser does not support video playback.
        </video>
    """ if VIDEO_PATH.exists() else """
        <p>Processed video not found. Run detector.py first.</p>
    """

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>REFLEX AI Dashboard</title>

        <meta name="viewport" content="width=device-width, initial-scale=1">

        <style>

            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                padding: 25px;
                background: #101827;
                color: white;
                font-family: Arial, sans-serif;
            }}

            h1 {{
                color: #38bdf8;
            }}

            .subtitle {{
                color: #aab5c5;
            }}

            .cards {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 15px;
                margin: 25px 0;
            }}

            .card {{
                background: #1e293b;
                padding: 20px;
                border-radius: 10px;
            }}

            .card h3 {{
                color: #94a3b8;
                margin-top: 0;
            }}

            .card p {{
                font-size: 28px;
                color: #38bdf8;
                font-weight: bold;
                margin-bottom: 0;
            }}

            .section {{
                background: #1e293b;
                padding: 20px;
                border-radius: 10px;
                margin-top: 25px;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
            }}

            th, td {{
                padding: 12px;
                border-bottom: 1px solid #334155;
                text-align: left;
            }}

            th {{
                color: #38bdf8;
            }}

            .table-container {{
                overflow-x: auto;
            }}

            video {{
                border-radius: 10px;
                max-height: 450px;
            }}

        </style>
    </head>

    <body>

        <h1>REFLEX AI</h1>

        <p class="subtitle">
            Vehicle Detection and Tracking Dashboard
        </p>

        <div class="cards">

            <div class="card">
                <h3>Unique Vehicles</h3>
                <p>{total_vehicles}</p>
            </div>

            <div class="card">
                <h3>Cars</h3>
                <p>{vehicle_counts["car"]}</p>
            </div>

            <div class="card">
                <h3>Motorcycles</h3>
                <p>{vehicle_counts["motorcycle"]}</p>
            </div>

            <div class="card">
                <h3>Buses</h3>
                <p>{vehicle_counts["bus"]}</p>
            </div>

            <div class="card">
                <h3>Trucks</h3>
                <p>{vehicle_counts["truck"]}</p>
            </div>

        </div>

        <div class="section">

            <h2>Processed Vehicle Detection Video</h2>

            {video_section}

        </div>

        <div class="section">

            <h2>Vehicle Event Log</h2>

            <div class="table-container">

                <table>

                    <thead>
                        <tr>
                            <th>Frame</th>
                            <th>Timestamp</th>
                            <th>Vehicle ID</th>
                            <th>Vehicle Type</th>
                            <th>Direction</th>
                            <th>Speed (km/h)</th>
                        </tr>
                    </thead>

                    <tbody>
                        {table_rows}
                    </tbody>

                </table>

            </div>

        </div>

    </body>
    </html>
    """

    return HTMLResponse(content=html_content)


# --------------------------------------------------
# 6. PROCESSED VIDEO ENDPOINT
# --------------------------------------------------

@app.get("/video")
def get_video():

    if not VIDEO_PATH.exists():
        return {"error": "Processed video not found"}

    return FileResponse(
        VIDEO_PATH,
        media_type="video/mp4"
    )
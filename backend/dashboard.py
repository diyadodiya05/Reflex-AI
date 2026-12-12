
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

    # --------------------------------------------------
    # SYSTEM STATUS
    # --------------------------------------------------

    log_status = "Available" if LOG_PATH.exists() else "Missing"
    video_status = "Available" if VIDEO_PATH.exists() else "Missing"

    log_class = "available" if LOG_PATH.exists() else "missing"
    video_class = "available" if VIDEO_PATH.exists() else "missing"

    # --------------------------------------------------
    # COUNT UNIQUE VEHICLES
    # --------------------------------------------------

    unique_vehicles = {}

    for vehicle in vehicles:

        vehicle_id = vehicle.get("Vehicle ID", "")

        if vehicle_id:
            unique_vehicles[vehicle_id] = vehicle.get(
                "Vehicle Type", "Unknown"
            ).lower()

    total_vehicles = len(unique_vehicles)

    # --------------------------------------------------
    # VEHICLE COUNTS
    # --------------------------------------------------

    vehicle_counts = {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0
    }

    for vehicle_type in unique_vehicles.values():

        if vehicle_type in vehicle_counts:
            vehicle_counts[vehicle_type] += 1

    # --------------------------------------------------
    # VEHICLE DISTRIBUTION BARS
    # --------------------------------------------------

    max_count = max(vehicle_counts.values(), default=0)

    distribution_rows = ""

    for vehicle_type, count in vehicle_counts.items():

        percentage = (
            (count / max_count) * 100
            if max_count > 0 else 0
        )

        distribution_rows += f"""
        <div class="distribution-item">

            <div class="distribution-label">
                <span>{vehicle_type.capitalize()}</span>
                <span>{count}</span>
            </div>

            <div class="bar-background">
                <div class="bar-fill"
                     style="width: {percentage:.1f}%;">
                </div>
            </div>

        </div>
        """

    # --------------------------------------------------
    # LATEST 20 VEHICLE RECORDS
    # --------------------------------------------------

    table_rows = ""

    for vehicle in reversed(vehicles[-20:]):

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
            <td>#{vehicle_id}</td>
            <td>{vehicle_type.capitalize()}</td>
            <td>{direction}</td>
            <td>{speed}</td>
        </tr>
        """

    if not table_rows:

        table_rows = """
        <tr>
            <td colspan="6" class="empty-message">
                No vehicle records found. Run detector.py first.
            </td>
        </tr>
        """

    # --------------------------------------------------
    # PROCESSED VIDEO
    # --------------------------------------------------

    video_section = """
        <video controls width="100%">
            <source src="/video" type="video/mp4">
            Your browser does not support video playback.
        </video>
    """ if VIDEO_PATH.exists() else """
        <div class="video-placeholder">
            Processed video not found.
            Please run detector.py first.
        </div>
    """

    # --------------------------------------------------
    # 5. DASHBOARD HTML
    # --------------------------------------------------

    html_content = f"""
    <!DOCTYPE html>
    <html>

    <head>

        <title>REFLEX AI | Traffic Monitoring</title>

        <meta name="viewport" content="width=device-width, initial-scale=1">

        <style>

            * {{
                box-sizing: border-box;
            }}

            html {{
                scroll-behavior: smooth;
            }}

            body {{
                margin: 0;
                padding: 0;
                background: #080808;
                color: #ffffff;
                font-family: Arial, sans-serif;
            }}

            /* NAVIGATION BAR */

            .navbar {{
                height: 65px;
                padding: 0 35px;
                display: flex;
                justify-content: space-between;
                align-items: center;
                background: #0d0d0d;
                border-bottom: 1px solid #252525;
                position: sticky;
                top: 0;
                z-index: 100;
            }}

            .brand {{
                color: #38bdf8;
                font-size: 23px;
                font-weight: bold;
                letter-spacing: 1px;
            }}

            .nav-links {{
                display: flex;
                gap: 30px;
            }}

            .nav-links a {{
                color: #aaaaaa;
                text-decoration: none;
                font-size: 14px;
                padding: 23px 0;
            }}

            .nav-links a:hover {{
                color: #38bdf8;
                border-bottom: 2px solid #38bdf8;
            }}

            /* MAIN CONTAINER */

            .container {{
                max-width: 1500px;
                margin: auto;
                padding: 30px;
            }}

            .page-heading {{
                margin-bottom: 25px;
            }}

            .page-heading h1 {{
                font-size: 27px;
                margin: 0 0 8px;
            }}

            .subtitle {{
                color: #888888;
                font-size: 14px;
                margin: 0;
            }}

            /* COMMON PANELS */

            .panel {{
                background: #111111;
                border: 1px solid #252525;
                border-radius: 10px;
                padding: 22px;
                min-width: 0;
            }}

            .panel h2 {{
                font-size: 18px;
                margin: 0 0 20px;
            }}

            /* SYSTEM STATUS */

            .status-grid {{
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 15px;
                margin-bottom: 25px;
            }}

            .status-row {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 15px;
                background: #151515;
                border: 1px solid #292929;
                border-radius: 8px;
            }}

            .status {{
                padding: 6px 12px;
                border-radius: 20px;
                font-size: 12px;
                font-weight: bold;
            }}

            .available {{
                background: #12351f;
                color: #4ade80;
            }}

            .missing {{
                background: #451b1b;
                color: #f87171;
            }}

            /* VEHICLE STATISTICS */

            .stats-grid {{
                display: grid;
                grid-template-columns: repeat(5, 1fr);
                gap: 15px;
                margin-bottom: 25px;
            }}

            .stat-card {{
                background: #111111;
                border: 1px solid #292929;
                border-radius: 10px;
                padding: 22px;
            }}

            .stat-card p {{
                color: #999999;
                font-size: 13px;
                margin: 0 0 15px;
            }}

            .stat-card h2 {{
                color: #38bdf8;
                font-size: 30px;
                margin: 0;
            }}

            /* MAIN DASHBOARD GRID */

            .dashboard-grid {{
                display: grid;
                grid-template-columns: 1.5fr 1fr;
                gap: 20px;
                margin-bottom: 25px;
            }}

            /* VIDEO */

            video {{
                display: block;
                width: 100%;
                max-height: 480px;
                background: #000000;
                border-radius: 8px;
            }}

            .video-placeholder {{
                min-height: 250px;
                display: flex;
                justify-content: center;
                align-items: center;
                background: #080808;
                color: #999999;
                border-radius: 8px;
            }}

            /* DISTRIBUTION */

            .distribution-item {{
                margin-bottom: 22px;
            }}

            .distribution-label {{
                display: flex;
                justify-content: space-between;
                color: #cccccc;
                font-size: 14px;
                margin-bottom: 9px;
            }}

            .bar-background {{
                height: 9px;
                background: #292929;
                border-radius: 10px;
                overflow: hidden;
            }}

            .bar-fill {{
                height: 100%;
                background: #38bdf8;
                border-radius: 10px;
            }}

            /* VEHICLE EVENT TABLE */

            .table-container {{
                overflow-x: auto;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
                min-width: 650px;
            }}

            th, td {{
                padding: 15px 12px;
                text-align: left;
                border-bottom: 1px solid #292929;
                font-size: 13px;
            }}

            th {{
                color: #38bdf8;
                font-weight: bold;
            }}

            td {{
                color: #dddddd;
            }}

            tbody tr:hover {{
                background: #191919;
            }}

            .empty-message {{
                text-align: center;
                color: #999999;
                padding: 30px;
            }}

            /* FOOTER */

            .footer {{
                text-align: center;
                color: #666666;
                padding: 25px;
                font-size: 12px;
            }}

            /* RESPONSIVE DESIGN */

            @media (max-width: 1000px) {{

                .stats-grid {{
                    grid-template-columns: repeat(3, 1fr);
                }}

                .dashboard-grid {{
                    grid-template-columns: 1fr;
                }}

            }}

            @media (max-width: 600px) {{

                .navbar {{
                    padding: 0 15px;
                }}

                .brand {{
                    font-size: 19px;
                }}

                .nav-links {{
                    gap: 15px;
                }}

                .container {{
                    padding: 15px;
                }}

                .status-grid {{
                    grid-template-columns: 1fr;
                }}

                .stats-grid {{
                    grid-template-columns: repeat(2, 1fr);
                }}

                .stat-card {{
                    padding: 15px;
                }}

                .stat-card h2 {{
                    font-size: 25px;
                }}

            }}

        </style>

    </head>

    <body>

        <!-- NAVIGATION BAR -->

        <nav class="navbar">

            <div class="brand">
                REFLEX AI
            </div>

            <div class="nav-links">
                <a href="#dashboard">Dashboard</a>
                <a href="#analytics">Analytics</a>
                <a href="#activity">Reports</a>
            </div>

        </nav>


        <main class="container" id="dashboard">

            <!-- PAGE HEADING -->

            <div class="page-heading">

                <h1>Traffic Monitoring Dashboard</h1>

                <p class="subtitle">
                    Vehicle Detection and Tracking System
                </p>

            </div>


            <!-- SYSTEM STATUS -->

            <section class="panel">

                <h2>System Status</h2>

                <div class="status-grid">

                    <div class="status-row">

                        <span>Vehicle Event Log</span>

                        <span class="status {log_class}">
                            {log_status}
                        </span>

                    </div>

                    <div class="status-row">

                        <span>Processed Video</span>

                        <span class="status {video_class}">
                            {video_status}
                        </span>

                    </div>

                </div>

            </section>


            <!-- VEHICLE STATISTICS -->

            <section id="analytics">

                <h2 style="margin: 28px 0 15px;">
                    Vehicle Statistics
                </h2>

                <div class="stats-grid">

                    <div class="stat-card">
                        <p>Unique Vehicles</p>
                        <h2>{total_vehicles}</h2>
                    </div>

                    <div class="stat-card">
                        <p>Cars</p>
                        <h2>{vehicle_counts["car"]}</h2>
                    </div>

                    <div class="stat-card">
                        <p>Motorcycles</p>
                        <h2>{vehicle_counts["motorcycle"]}</h2>
                    </div>

                    <div class="stat-card">
                        <p>Buses</p>
                        <h2>{vehicle_counts["bus"]}</h2>
                    </div>

                    <div class="stat-card">
                        <p>Trucks</p>
                        <h2>{vehicle_counts["truck"]}</h2>
                    </div>

                </div>

            </section>


            <!-- VIDEO AND DISTRIBUTION -->

            <div class="dashboard-grid">

                <section class="panel">

                    <h2>Processed Vehicle Detection</h2>

                    {video_section}

                </section>


                <section class="panel">

                    <h2>Vehicle Distribution</h2>

                    {distribution_rows}

                    <p class="subtitle">
                        Distribution based on unique tracked vehicle IDs.
                    </p>

                </section>

            </div>


            <!-- VEHICLE EVENT LOG -->

            <section class="panel" id="activity">

                <h2>Recent Vehicle Activity</h2>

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

            </section>


        </main>


        <!-- FOOTER -->

        <footer class="footer">
            REFLEX AI | Vehicle Detection and Tracking Dashboard
        </footer>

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

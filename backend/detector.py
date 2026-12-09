
from ultralytics import YOLO
import cv2
from pathlib import Path
import csv

# --------------------------------------------------
# 1. PROJECT PATHS AND YOLO MODEL
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

video_path = BASE_DIR / "videos" / "road_video.mp4"
output_path = BASE_DIR / "results" / "yolo_detected_video.mp4"
log_path = BASE_DIR / "results" / "vehicle_event_log.csv"

output_path.parent.mkdir(parents=True, exist_ok=True)

model = YOLO("yolov8n.pt")

# Store vehicle movement history
track_history = {}

# Store consecutive overlap frames for vehicle pairs
overlap_counter = {}

# Store previous speed of each vehicle
speed_history = {}

# Store unique tracking IDs
seen_track_ids = set()

vehicle_counts = {
    "car": 0,
    "motorcycle": 0,
    "bus": 0,
    "truck": 0
}

# --------------------------------------------------
# 2. OPEN VIDEO
# --------------------------------------------------

cap = cv2.VideoCapture(str(video_path))

if not cap.isOpened():
    print("Error: Could not open input video.")
    exit()

fps = cap.get(cv2.CAP_PROP_FPS)
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

if fps <= 0:
    fps = 30

fourcc = cv2.VideoWriter_fourcc(*"mp4v")

writer = cv2.VideoWriter(
    str(output_path),
    fourcc,
    fps,
    (width, height)
)

if not writer.isOpened():
    print("Error: Could not create output video.")
    cap.release()
    exit()

# --------------------------------------------------
# 3. CREATE VIDEO WINDOW
# --------------------------------------------------

window_name = "REFLEX AI - Vehicle Detection"

cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
cv2.resizeWindow(window_name, 900, 600)

frame_count = 0

# Create vehicle event log
log_file = open(
    log_path,
    mode="w",
    newline="",
    encoding="utf-8"
)

csv_writer = csv.writer(log_file)

# Add column headings
csv_writer.writerow([
    "Frame",
    "Timestamp (sec)",
    "Vehicle ID",
    "Vehicle Type",
    "Direction",
    "Approx Speed (km/h)"
])

# --------------------------------------------------
# 4. PROCESS VIDEO FRAME BY FRAME
# --------------------------------------------------

while True:

    success, frame = cap.read()

    if not success:
        print("Video processing completed.")
        break

    # YOLO vehicle detection and ByteTrack tracking
    results = model.track(
        frame,
        persist=True,
        tracker="bytetrack.yaml",
        classes=[2, 3, 5, 7],
        conf=0.10,
        verbose=False
    )

    result = results[0]

    annotated_frame = result.plot()

    # Store vehicles detected in current frame
    current_vehicles = []

    # Store suspicious vehicle IDs for current frame
    sudden_slowdown_ids = set()
    unusual_movement_ids = set()

    # --------------------------------------------------
    # 5. VEHICLE TRACKING
    # --------------------------------------------------

    if result.boxes is not None and result.boxes.id is not None:

        for box in result.boxes:

            track_id = int(box.id[0])
            class_id = int(box.cls[0])

            class_name = model.names[class_id]

            x1, y1, x2, y2 = map(
                int, box.xyxy[0]
            )

            # Calculate centre point
            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)

            center_point = (center_x, center_y)

            # Store vehicle information
            current_vehicles.append({
                "id": track_id,
                "center": center_point,
                "width": x2 - x1,
                "height": y2 - y1,
                "box": (x1, y1, x2, y2)
            })

            # Count unique tracking IDs
            if track_id not in seen_track_ids:

                seen_track_ids.add(track_id)

                if class_name in vehicle_counts:
                    vehicle_counts[class_name] += 1

            # Initialize tracking history
            if track_id not in track_history:
                track_history[track_id] = []

            track_history[track_id].append(center_point)

            # Keep latest 30 positions
            if len(track_history[track_id]) > 30:
                track_history[track_id].pop(0)

            # --------------------------------------------------
            # 6. DIRECTION AND UNUSUAL MOVEMENT DETECTION
            # --------------------------------------------------

            direction = "Calculating"
            unusual_movement = False

            if len(track_history[track_id]) >= 2:

                previous_x, previous_y = track_history[track_id][-2]
                current_x, current_y = track_history[track_id][-1]

                dx = current_x - previous_x
                dy = current_y - previous_y

                # Detect horizontal direction reversal
                if len(track_history[track_id]) >= 3:

                    previous_dx = (
                        track_history[track_id][-2][0]
                        - track_history[track_id][-3][0]
                    )

                    if (
                        dx * previous_dx < 0
                        and abs(dx) > 5
                        and abs(previous_dx) > 5
                    ):
                        unusual_movement = True

                # Calculate direction
                if abs(dx) < 2 and abs(dy) < 2:
                    direction = "Stationary"

                elif abs(dx) >= abs(dy):
                    direction = "Right" if dx > 0 else "Left"

                else:
                    direction = "Down" if dy > 0 else "Up"

            # --------------------------------------------------
            # 7. SPEED ESTIMATION IN KM/H
            # --------------------------------------------------

            # Placeholder scale; not physically calibrated
            PIXELS_TO_METERS = 0.1

            positions = track_history[track_id]
            speed_kmh = 0.0

            if len(positions) >= 2:

                intervals = min(5, len(positions) - 1)

                previous_x, previous_y = positions[-(intervals + 1)]
                current_x, current_y = positions[-1]

                distance_pixels = (
                    (current_x - previous_x) ** 2
                    + (current_y - previous_y) ** 2
                ) ** 0.5

                elapsed_time = intervals / fps

                speed_mps = (
                    distance_pixels * PIXELS_TO_METERS
                    / elapsed_time
                )

                speed_kmh = speed_mps * 3.6

            # --------------------------------------------------
            # 8. SUDDEN SPEED REDUCTION DETECTION
            # --------------------------------------------------

            previous_speed = speed_history.get(track_id)

            sudden_slowdown = (
                previous_speed is not None
                and previous_speed > 10
                and speed_kmh < previous_speed * 0.5
            )

            speed_history[track_id] = speed_kmh

            if sudden_slowdown:

                sudden_slowdown_ids.add(track_id)

                cv2.putText(
                    annotated_frame,
                    "SUDDEN SPEED REDUCTION!",
                    (x1, min(y2 + 45, height - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2
                )

                print(
                    f"Vehicle {track_id}: "
                    "Sudden speed reduction detected!"
                )

            # --------------------------------------------------
            # 9. DISPLAY DIRECTION AND SPEED
            # --------------------------------------------------

            label = f"{direction} | Speed: {speed_kmh:.1f} km/h"
            
            # Save vehicle information in CSV
            csv_writer.writerow([
                frame_count,
                round(frame_count / fps, 2),
                track_id,
                class_name,
                direction,
                round(speed_kmh, 2)
            ])

            if sudden_slowdown:
                label += " | SUDDEN SLOWDOWN"

            text_y = min(y2 + 20, height - 10)

            cv2.putText(
                annotated_frame,
                label,
                (x1, text_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 255),
                2
            )

            # Display unusual movement warning
            if unusual_movement:

                unusual_movement_ids.add(track_id)

                cv2.putText(
                    annotated_frame,
                    "UNUSUAL MOVEMENT!",
                    (x1, min(y2 + 70, height - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2
                )

                print(
                    f"Vehicle {track_id}: "
                    "Unusual movement detected!"
                )

            # --------------------------------------------------
            # 10. DRAW VEHICLE MOVEMENT TRAILS
            # --------------------------------------------------

            points = track_history[track_id]

            for i in range(1, len(points)):

                cv2.line(
                    annotated_frame,
                    points[i - 1],
                    points[i],
                    (0, 255, 0),
                    2
                )

    # --------------------------------------------------
    # 11. PERSISTENT VEHICLE OVERLAP DETECTION
    # --------------------------------------------------

    warning_pairs = []
    current_overlap_pairs = set()

    for i in range(len(current_vehicles)):

        for j in range(i + 1, len(current_vehicles)):

            vehicle_a = current_vehicles[i]
            vehicle_b = current_vehicles[j]

            a_x1, a_y1, a_x2, a_y2 = vehicle_a["box"]
            b_x1, b_y1, b_x2, b_y2 = vehicle_b["box"]

            overlap_x = max(
                0,
                min(a_x2, b_x2) - max(a_x1, b_x1)
            )

            overlap_y = max(
                0,
                min(a_y2, b_y2) - max(a_y1, b_y1)
            )

            overlap_area = overlap_x * overlap_y

            if overlap_area > 0:

                pair = tuple(sorted((
                    vehicle_a["id"],
                    vehicle_b["id"]
                )))

                current_overlap_pairs.add(pair)

                overlap_counter[pair] = (
                    overlap_counter.get(pair, 0) + 1
                )

                if overlap_counter[pair] >= 3:
                    warning_pairs.append(pair)

    # Remove pairs that are no longer overlapping
    for pair in list(overlap_counter.keys()):

        if pair not in current_overlap_pairs:
            del overlap_counter[pair]

    # Display persistent overlap warning
    if warning_pairs:

        cv2.putText(
            annotated_frame,
            "ALERT: VEHICLE OVERLAP DETECTED!",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            3
        )

        for id_a, id_b in warning_pairs:

            print(
                f"WARNING: Vehicles {id_a} and {id_b} "
                "overlapped for at least 3 frames!"
            )

    # --------------------------------------------------
    # 12. VEHICLE-SPECIFIC ACCIDENT RISK DETECTION
    # --------------------------------------------------

    for id_a, id_b in warning_pairs:

        suspicious_signals = 1  # Persistent overlap

        # Check whether either vehicle suddenly slowed down
        if (
            id_a in sudden_slowdown_ids
            or id_b in sudden_slowdown_ids
        ):
            suspicious_signals += 1

        # Check whether either vehicle showed unusual movement
        if (
            id_a in unusual_movement_ids
            or id_b in unusual_movement_ids
        ):
            suspicious_signals += 1

        # Two or more suspicious signals
        if suspicious_signals >= 2:

            cv2.putText(
                annotated_frame,
                "POTENTIAL ACCIDENT RISK - REVIEW REQUIRED!",
                (20, 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

            print(
                f"POTENTIAL ACCIDENT RISK: "
                f"Vehicles {id_a} and {id_b}"
            )

    # --------------------------------------------------
    # 13. DISPLAY AND SAVE VIDEO
    # --------------------------------------------------

    cv2.imshow(window_name, annotated_frame)

    writer.write(annotated_frame)

    frame_count += 1

    print("Processing frame:", frame_count)

    # Press Q to stop processing
    if cv2.waitKey(1) & 0xFF == ord("q"):
        print("Video stopped by user.")
        break

# --------------------------------------------------
# 14. RELEASE RESOURCES
# --------------------------------------------------

cap.release()
writer.release()
log_file.close()

cv2.destroyAllWindows()

# --------------------------------------------------
# 15. FINAL PROJECT SUMMARY
# --------------------------------------------------

print("\n========== REFLEX AI SUMMARY ==========")

print("Total frames processed:", frame_count)

print("Total unique tracking IDs:", len(seen_track_ids))

print("\nVehicle counts:")

for vehicle, count in vehicle_counts.items():
    print(vehicle, ":", count)

print("\nOutput saved at:", output_path)

print("\nREFLEX AI processing completed!")

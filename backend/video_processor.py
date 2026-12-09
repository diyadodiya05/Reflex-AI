
import cv2
from pathlib import Path

# Step 1: Find the project folder
project_folder = Path(__file__).resolve().parent.parent

# Step 2: Input and output video paths
video_path = project_folder / "videos" / "road_video.mp4"
output_path = project_folder / "results" / "processed_video.mp4"

# Step 3: Open input video
cap = cv2.VideoCapture(str(video_path))

if not cap.isOpened():
    print("ERROR: Could not open input video!")
    exit()

print("Input video opened successfully!")

# Step 4: Get video properties
fps = cap.get(cv2.CAP_PROP_FPS)
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

print("FPS:", fps)
print("Width:", width)
print("Height:", height)

# Step 5: Create output folder
output_path.parent.mkdir(parents=True, exist_ok=True)

# Step 6: Select video codec
fourcc = cv2.VideoWriter_fourcc(*"mp4v")

# Step 7: Create video writer
writer = cv2.VideoWriter(
    str(output_path),
    fourcc,
    fps,
    (width, height)
)

if not writer.isOpened():
    print("ERROR: Could not create output video!")
    cap.release()
    exit()

print("Output video writer created!")

# Step 8: Initialize frame counter
frame_count = 0

# Step 9: Process video frames
while True:

    success, frame = cap.read()

    if not success:
        break

    frame_count += 1

    # Add frame number to frame
    cv2.putText(
        frame,
        f"REFLEX AI - Frame: {frame_count}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 0, 255),
        2
    )

    # Display processed frame
    cv2.imshow("REFLEX AI - Processed Video", frame)

    # Save processed frame
    writer.write(frame)

    # Press q to stop
    if cv2.waitKey(max(1, int(1000 / fps))) & 0xFF == ord("q"):
        break

# Step 10: Release resources
cap.release()
writer.release()
cv2.destroyAllWindows()

print("Total frames processed:", frame_count)
print("Processed video saved at:", output_path)
print("Processing completed!")

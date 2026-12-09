
import cv2
from pathlib import Path

# Find project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Video location
video_path = BASE_DIR / "videos" / "road_video.mp4"

# Open video from the beginning
cap = cv2.VideoCapture(str(video_path))

frame_count = 0

while True:

    success, frame = cap.read()

    if not success:
        print("Cannot read next frame.")
        break

    frame_count += 1

    print("Successfully read frame:", frame_count)

cap.release()

print("Total readable frames:", frame_count)

import cv2
import time
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions

options = vision.HandLandmarkerOptions(
    base_options= BaseOptions(
        model_asset_path="hand_landmarker.task"
    ),
    num_hands=1
)
camera = cv2.VideoCapture(1, cv2.CAP_AVFOUNDATION)
print(camera.isOpened())
time.sleep(2)
detector = vision.HandLandmarker.create_from_options(options)

while True:
    sucess, frame = camera.read()
    print(frame.mean() if sucess else "No frame")
    if not sucess:
        time.sleep(0.1)
        continue
    
    cv2.imshow("AIRTOUCH", frame)

    if cv2.waitKey(1) == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()

import math
import cv2
import time
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
import pyautogui

missing_frames = 0

# screen size
screen_width, screen_height = pyautogui.size()

# hand recognition model options, baiscally the model that puts the dots on the hand.
options = vision.HandLandmarkerOptions(
    base_options= BaseOptions(
        model_asset_path="hand_landmarker.task"
    ),
    num_hands=1,
    running_mode=vision.RunningMode.VIDEO,
    min_hand_detection_confidence=0.65,
    min_hand_presence_confidence=0.65,
    min_tracking_confidence=0.65
)

#camera setup
camera = cv2.VideoCapture(1, cv2.CAP_AVFOUNDATION)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
camera.set(cv2.CAP_PROP_FPS, 60)
print(camera.isOpened())
time.sleep(2)
detector = vision.HandLandmarker.create_from_options(options)


pyautogui.PAUSE = 0 # no delay between pyautogui actions

# cursor/mouse movements
smooth_x, smooth_y = pyautogui.position()
is_pinching = False

def finger_angle(a,b,c):
    ab = (a.x - b.x, a.y - b.y, a.z - b.z)
    cb = (c.x - b.x, c.y - b.y, c.z - b.z)

    dot = sum(x * y for x,y in zip(ab, cb))
    length = math.hypot(*ab) * math.hypot(*cb)

    if length == 0:
        return 0.0

    cosine = max(-1, min(1, dot / length))
    return math.degrees(math.acos(cosine))

def finger_distance(a,b):
    return math.hypot(
        a.x - b.x,
        a.y - b.y,
        a.z - b.z
    )

cv2.namedWindow("AIRTOUCH", cv2.WINDOW_NORMAL)
cv2.resizeWindow("AIRTOUCH", 640, 480)
while True:
    sucess, frame = camera.read()
    if not sucess:
        time.sleep(0.1)
        continue

    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb_frame
    )
    result = detector.detect_for_video(
        mp_image,
        time.monotonic_ns() // 1_000_000
        )

    height, width = frame.shape[:2]

    if not result.hand_landmarks:
        missing_frames += 1

        if missing_frames == 11:
            is_pinching = False
    else:
        missing_frames = 0


    for hand in result.hand_landmarks:
        index_tip = hand[8]
        thumb_tip = hand[4]
        palm_size = max(finger_distance(hand[0], hand[9]), 0.001)
        distance = finger_distance(thumb_tip, index_tip) / palm_size
        middle_distance = finger_distance(hand[4], hand[12]) / palm_size
        ring_distance = finger_distance(hand[4], hand[16]) / palm_size
        pinky_distance = finger_distance(hand[4], hand[20]) / palm_size
        index_open = finger_angle(hand[5], hand[6], hand[8]) > 140
        middle_open = finger_angle(hand[9], hand[10], hand[12]) > 150
        ring_open = finger_angle(hand[13], hand[14], hand[16]) > 150
        pinky_open = finger_angle(hand[17], hand[18], hand[20]) > 150

        other_finger_folded = (
            not middle_open
            and not ring_open
            and not pinky_open
        )
        can_move_cursor = (
            index_open
            and other_finger_folded
            and distance > 0.40
            and not is_pinching
        )
        # this will be mouse position
        index_x = int(index_tip.x * width)
        index_y = int(index_tip.y * height)
        # Map the index finger position to the screen
        mouse_x = int((index_x / width) * screen_width)
        mouse_y = int((index_y / height) * screen_height)
        valid_pinch = (
            other_finger_folded
            and distance < 0.22
            and distance + 0.08 < min(
                middle_distance,
                ring_distance,
                pinky_distance
            )
        )

        if valid_pinch and not is_pinching:
            pyautogui.click()
            is_pinching = True
        elif distance > 0.35:
            is_pinching = False

        if can_move_cursor:
            movement = math.hypot(
                mouse_x - smooth_x,
                mouse_y - smooth_y
            )
            alpha = min(0.45, 0.08 + movement / 1000)

            if movement > 3:
                smooth_x += (mouse_x - smooth_x) * alpha
                smooth_y += (mouse_y - smooth_y) * alpha
                pyautogui.moveTo(int(smooth_x), int(smooth_y))
        else:
            smooth_x, smooth_y = pyautogui.position()

        for landmark in hand:
            x = int(landmark.x * width)
            y = int(landmark.y * height)
            cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)

    cv2.imshow("AIRTOUCH", frame)
    if cv2.waitKey(1) == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()

import math
import cv2
import time
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
import pyautogui
from collections import deque
from PyQt6.QtWidgets import QApplication
from overlay import AirOverlay
from precision import PrecisionEngine
from touch import TouchEngine

app = QApplication([])
air_overlay = AirOverlay()
precision = PrecisionEngine()
touch = TouchEngine()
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
smoothing = 0.25
is_pinching = False


# scrolling settings
previous_scroll_y = None
scroll_accumulator = 0.0
scroll_sensitivity = 120


def draw_air_surface(frame):
    height, width = frame.shape[:2]
    overlay = frame.copy()
    spacing = 20

    for x in range(0, width, spacing):
        for y in range(0, height, spacing):
            cv2.circle(
                overlay,
                (x, y),
                2,
                (255, 220, 80),
                -1
            )
    cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

    cv2.putText(
        frame,
        "Air Mode Active",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 220, 80),
        2
    )
    return frame

# makes sure fingers can be little relaxed and still be considered open, this is important for the scrolling gesture.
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

# scrool activation and idle gesture and settings
airscroll_active = False
activation_frames = 0
idle_frames = 0

# revolutionary (atleast for me) aero touch screen settings
air_x = None
air_y = None

aim_gain = 1.8

def air_hover(frame, hand):
    global air_x, air_y

    height, width = frame.shape[:2]

    tip = hand[8]
    joint = hand[6]

    target_x = tip.x + (tip.x - joint.x) * aim_gain
    target_y = tip.y + (tip.y - joint.y) * aim_gain

    target_x = max(0, min(1, target_x))
    target_y = max(0, min(1, target_y))

    x, y = precision.update(target_x, target_y)

    x, y = touch.update(hand, width, height, x, y, precision.locked)

    air_x = int(x * width)
    air_y = int(y * height)
    return frame

# Create the preview window once, not once per camera frame.
cv2.namedWindow("AIRTOUCH", cv2.WINDOW_NORMAL)

#document below later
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

    height, width, waste = frame.shape

    if not result.hand_landmarks:
        missing_frames += 1
        activation_frames = 0
        idle_frames = 0

        if missing_frames > 10:
            touch.reset()
            precision.reset()
            air_x, air_y = None, None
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

        activate_scroll = (
            index_open and middle_open
            and not ring_open and not pinky_open
        )
        idle_gesture = (
            finger_angle(hand[5], hand[6], hand[8]) < 100
            and finger_angle(hand[9], hand[10], hand[12]) < 100
            and finger_angle(hand[13], hand[14], hand[16]) < 100
            and finger_angle(hand[17], hand[18], hand[20]) < 100
        ) # cancels scrolling mode and reeutrns to normal mouse movement and also will be useful in future.sa

       

        thumb_open = math.hypot(
            hand[4].x - hand[5].x,
            hand[4].y - hand[5].y
        ) > 0.08
        other_finger_folded = (
            not middle_open
            and not ring_open
            and not pinky_open
        )
        move_mode = (
            index_open
            and not middle_open
            and not ring_open
            and not pinky_open
            and distance > 0.40
            and not is_pinching
            and not airscroll_active
        )
        # this will be mouse position
        index_x = int(index_tip.x * width)
        index_y = int(index_tip.y * height)
        # Map the index finger position to the screen
        mouse_x = int((index_x / width) * screen_width)
        mouse_y = int((index_y / height) * screen_height)

        # Keep pinch detection separate from the current mode.
        # Otherwise Air Mode can mistake a click for the exit gesture.
        pinch_gesture = (
            distance < 0.22
            and distance + 0.08 < min(
                middle_distance,
                ring_distance,
                pinky_distance
            )
            and other_finger_folded
        )
        valid_pinch = pinch_gesture and not airscroll_active

        if valid_pinch:
            if not is_pinching:
                pyautogui.click()
                is_pinching = True
        elif distance > 0.35:
            is_pinching = False

        if airscroll_active:
            # A pinch/click is not the command to leave Air Mode.
            if idle_gesture and not pinch_gesture:
                idle_frames += 1
            else: 
                idle_frames = 0

            if idle_frames > 20:
                airscroll_active = False
                idle_frames = 0
                activation_frames = 0
                touch.reset()
                precision.reset()
                air_x, air_y = None, None
                print("Exited Air Mode")
            elif not idle_gesture:
                if index_open or touch.state in (
                    "APPROACH", "CONTACT"
                ):
                    frame = air_hover(frame, hand)
        else:
            if activate_scroll:
                activation_frames += 1
            else:
                activation_frames = 0

            if activation_frames > 5:
                airscroll_active = True
                activation_frames = 0
                idle_frames = 0
                touch.reset()
                precision.reset()
                print("Entered Air Mode")


        if move_mode and not airscroll_active:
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

        
        if not airscroll_active:
            for landmark in hand:
                x = int(landmark.x * width)
                y = int(landmark.y * height)
                cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)

    if airscroll_active:
        if not air_overlay.isVisible():
            air_overlay.activate()
        if air_x is not None and air_y is not None:
            air_overlay.update_pointer(air_x / width, air_y / height)
        else:
            air_overlay.update_pointer(None, None)
    else:
        if air_overlay.isVisible():
            air_overlay.deactivate()
    app.processEvents()

    mode_text = "Air Mode" if airscroll_active else "Normal Mode"

    cv2.putText(
        frame,
        mode_text,
        (20, 80),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2
    )
    cv2.imshow("AIRTOUCH", frame)

    if airscroll_active:
        cv2.resizeWindow("AIRTOUCH", 240, 180)
        cv2.moveWindow("AIRTOUCH", screen_width - 260, 50)
    else:
        cv2.resizeWindow("AIRTOUCH", 640, 480)

    if cv2.waitKey(1) == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()


## to do:
# make the pointer in air scroll precise before adding features

import math
import cv2
import time
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
import pyautogui
from collections import deque

# screen size
screen_width, screen_height = pyautogui.size()

# hand recognition model options, baiscally the model that puts the dots on the hand.
options = vision.HandLandmarkerOptions(
    base_options= BaseOptions(
        model_asset_path="hand_landmarker.task"
    ),
    num_hands=1
)

#camera setup
camera = cv2.VideoCapture(0, cv2.CAP_AVFOUNDATION)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
camera.set(cv2.CAP_PROP_FPS, 30)
print(camera.isOpened())
time.sleep()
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
air_deadzone = 0.02
air_min_speed = 0.18
air_max_speed = 0.85

def air_hover(frame, hand):
    global air_x, air_y
    height, width = frame.shape[:2]

    target_x = hand[8].x * width
    target_y = hand[8].y * height

    target_x = max(0, min(width -1, target_x))
    target_y = max(0, min(height - 1, target_y))

    if air_x is None or air_y is None:
        air_x, air_y = target_x, target_y

    dx = target_x - air_x
    dy = target_y - air_y

    movement = math.hypot(dx, dy)

    if movement < air_deadzone:
        speed = min(
            air_max_speed,
            air_min_speed + movement / 65
        )
        air_x += dx * speed
        air_y += dy * speed
    position = (int(air_x), int(air_y))

    cv2.circle(frame, position, 24, (255, 220, 80), 1)
    cv2.circle(frame, position, 12, (255, 220, 80), 2)
    cv2.circle(frame, position, 3, (255, 255, 255), -1)

    return position


#document below lateer
while True:
    sucess, frame = camera.read()
    print(frame.mean() if sucess else "No frame")
    if not sucess:
        time.sleep(0.1)
        continue
    
    
    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb_frame
    )
    result = detector.detect(mp_image)

    height, width, waste = frame.shape

    if not result.hand_landmarks:
        activation_frames = 0
        idle_frames = 0
        previous_scroll_y = None
        scroll_accumulator = 0.0
        air_x, air_y = None, None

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

        valid_pinch = (
            distance < 0.22
            and distance + 0.08 < min(
                middle_distance,
                ring_distance,
                pinky_distance
            )
            and not airscroll_active
        )

        if valid_pinch and other_finger_folded:
            if not is_pinching:
                pyautogui.click()
                is_pinching = True
        elif distance > 0.35:
            is_pinching = False

        if activate_scroll:
            activation_frames += 1
        else:
            activation_frames = 0

        if idle_gesture:
            idle_frames += 1
        else:
            idle_frames = 0

        if activation_frames > 5:
            airscroll_active = True
        elif idle_frames > 10:
            airscroll_active = False
                
        if airscroll_active:
            frame = air_hover(frame)
        else:
            air_x, air_y = None, None

        if airscroll_active and index_open and other_finger_folded:
            depth = (hand[8].z + hand[4].z) / palm_size
            if touch_depth is None:
                touch_depth = depth

            pressure = touch_depth - depth

            if not touching and pressure > touch_threshold:
                touching = True
                touch_start_y = hand[8].y
                touch_last_y = hand[8].y
                touch_start_time = time.monotonic()
                touch_scrolled = False
            if touching:
                movement_y = index_tip.y - touch_start_y

                if abs(movement_y) > 0.02:
                    touch_scrolled = True
                if touch_scrolled:
                    delta = index_tip.y - touch_start_y
                    scroll_accumulator += delta * 150
                    steps = int(scroll_accumulator)
                    if steps != 0:
                        pyautogui.scroll(steps)
                        scroll_accumulator -= steps
                touch_last_y = index_tip.y
                if pressure < relase_threshold:
                    if not touch_scrolled:
                        pyautogui.click()
                        touching = False
                        scroll_accumulator = 0.0
            color = (0, 255, 0) if touching else (255, 220, 80)
            cv2.circle(
                frame,
                (index_x, index_y),
                15,
                color,
                2
            )
            cv2.putText(
                frame,
                f"Depth: {pressure:.3f}",
                (20, 120),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                color,
                2
            )
        else:
            touch_depth = None
            touching = False
            scroll_accumulator = 0.0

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
        cv2.circle(frame, (index_x, index_y), 10, (255, 0, 0), -1)
        cv2.putText(
            frame,
            f"x: {index_x}, y: {index_y}",
            (20,40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0,255,0),
            2
        )
        if not airscroll_active:
            for landmark in hand:
                x = int(landmark.x * width)
                y = int(landmark.y * height)
                cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)

    if airscroll_active:
        frame = draw_air_surface(frame)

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
    if cv2.waitKey(1) == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()


## to do:
# document while true lop[]
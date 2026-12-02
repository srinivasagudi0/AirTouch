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


# cruise control settings
cruise_active = False
cruise_direction = 0
cruise_speed = 3
gesture_history = deque(maxlen=60)
last_scroll_time = 0
scroll_interval = 0.8



def detect_circle(history):
    if len(history) < 20:
        return False

    points = list(history)
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)

    angles = [
        math.atan2(y-cy, x-cx)
        for x, y in points
    ]

    total_rotation = 0

    for i in range(1, len(angles)):
        difference = angles[i] - angles[i-1]

        while difference > math.pi:
            difference -= 2 * math.pi
        while difference < -math.pi:
            difference += 2 * math.pi
        total_rotation += difference

    radius = sum(
        math.hypot(x-cx, y-cy)
        for x, y in points
    ) / len(points) if points else 0.0

    if radius < 0.025:
        return 0
    if total_rotation > math.pi * 1.5:
        return -1
    if total_rotation < -math.pi * 1.5:
        return 1
    return 0


# get the center point of index and middle fingetips, so that we can see what way it is turning (clock or counterclockwise, if we run it enough times.)
def get_fingertips_center(hand):
    index_tip = hand[8]
    middle_tip = hand[12]

    x = (index_tip.x + middle_tip.x) / 2
    y = (index_tip.y + middle_tip.y) / 2
    return x, y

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
                

        if airscroll_active and index_open and other_finger_folded:
            current_y = hand[8].y

            if previous_scroll_y is not None:
                delta = current_y - previous_scroll_y
                scroll_accumulator += delta * scroll_sensitivity
                steps = int(scroll_accumulator)

                if steps != 0:
                    pyautogui.scroll(steps)
                    scroll_accumulator -= steps
            previous_scroll_y = current_y
        else:
            previous_scroll_y = None
            scroll_accumulator = 0.0

        if move_mode:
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
        for landmark in hand:
            x = int(landmark.x * width)
            y = int(landmark.y * height)
            cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)

    mode_text = "AirScroll" if airscroll_active else "Normal"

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
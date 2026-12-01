import cv2

camera = cv2.VideoCapture(0)

while True:
    sucess, frame = camera.read()
    if not sucess:
        break

    cv2.imshow("AIRTOUCH", frame)

    if cv2.waitKey(1) == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
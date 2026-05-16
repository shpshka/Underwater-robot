import argparse
import math
import time


class ServoController:
    def __init__(self, port="", baud=9600):
        self.serial = None
        if not port:
            print("Arduino disabled. Use --port COM9 to send servo commands.")
            return

        try:
            import serial
        except ImportError as exc:
            raise RuntimeError("pyserial is not installed. Run: pip install pyserial") from exc

        self.serial = serial.Serial(port, baud, timeout=1)
        time.sleep(2)
        print(f"Arduino connected on {port} at {baud} baud.")

    def write_angle(self, angle):
        angle = max(0, min(180, int(angle)))
        command = f"angle:{angle}"
        print(command)
        if self.serial is not None:
            self.serial.write(f"{command}\n".encode("ascii"))

    def close(self):
        if self.serial is not None:
            self.serial.close()


def parse_args():
    parser = argparse.ArgumentParser(description="Control gripper servo with hand tracking.")
    parser.add_argument("--port", default="", help="Arduino serial port, for example COM9. Empty means dry run.")
    parser.add_argument("--baud", type=int, default=9600, help="Arduino baud rate.")
    parser.add_argument("--camera", type=int, default=0, help="Camera index.")
    parser.add_argument("--show", action="store_true", help="Show OpenCV preview window.")
    parser.add_argument("--min-change", type=int, default=3, help="Minimum angle change before sending a command.")
    return parser.parse_args()


def main():
    args = parse_args()

    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("opencv-python is not installed. Run: pip install opencv-python") from exc

    try:
        import mediapipe as mp
    except ImportError as exc:
        raise RuntimeError("mediapipe is not installed. Run: pip install mediapipe") from exc

    controller = ServoController(args.port, args.baud)

    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    if not cap.isOpened():
        controller.close()
        raise RuntimeError(f"Could not open camera index {args.camera}")

    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    hands = mp_hands.Hands(max_num_hands=1)
    last_angle = None

    try:
        while True:
            success, frame = cap.read()
            if not success:
                continue

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = hands.process(rgb_frame)

            if result.multi_hand_landmarks:
                hand_landmarks = result.multi_hand_landmarks[0]
                thumb_tip = hand_landmarks.landmark[4]
                index_tip = hand_landmarks.landmark[8]

                distance = math.sqrt((thumb_tip.x - index_tip.x) ** 2 + (thumb_tip.y - index_tip.y) ** 2)
                angle = max(0, min(180, int(distance * 500)))

                if last_angle is None or abs(angle - last_angle) >= args.min_change:
                    controller.write_angle(angle)
                    last_angle = angle

                if args.show:
                    for hand_lms in result.multi_hand_landmarks:
                        mp_drawing.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)

            if args.show:
                cv2.imshow("Hand Tracking", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        controller.close()


if __name__ == "__main__":
    main()

import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from models.common import DetectMultiBackend
from utils.augmentations import letterbox
from utils.general import non_max_suppression, scale_boxes
from utils.torch_utils import select_device


DEFAULT_WEIGHTS = ROOT / "runs" / "train" / "exp7" / "weights" / "best.pt"
IMAGE_EXTENSIONS = {".bmp", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}


class RobotArm:
    def __init__(self, port="", baud=9600):
        self.serial = None
        self.enabled = bool(port)
        if not self.enabled:
            print("Arduino disabled. Use --port COM9 to enable robot commands.")
            return

        try:
            import serial
        except ImportError as exc:
            raise RuntimeError("pyserial is not installed. Run: pip install pyserial") from exc

        self.serial = serial.Serial(port, baud, timeout=1)
        time.sleep(2)
        print(f"Arduino connected on {port} at {baud} baud.")

    def send(self, command):
        print(f"ARM -> {command}")
        if self.serial is not None:
            self.serial.write(f"{command}\n".encode("ascii"))

    def pick_sequence(self):
        for command in ("grab", "up", "release", "down", "home"):
            self.send(command)
            time.sleep(1.0)

    def close(self):
        if self.serial is not None:
            self.serial.close()


def parse_classes(raw):
    return {int(part.strip()) for part in raw.split(",") if part.strip()}


def class_name(model, cls):
    names = getattr(model, "names", {})
    if isinstance(names, dict):
        return names.get(cls, str(cls))
    if 0 <= cls < len(names):
        return names[cls]
    return str(cls)


def is_camera_source(source):
    return str(source).isdigit()


def preprocess(frame, img_size, device):
    img = letterbox(frame, new_shape=img_size)[0]
    img = img[:, :, ::-1].transpose(2, 0, 1)
    img = np.ascontiguousarray(img)
    img = torch.from_numpy(img).to(device).float() / 255.0
    return img.unsqueeze(0)


def detect_frame(model, device, frame, img_size, conf_thres, iou_thres):
    tensor = preprocess(frame, img_size, device)
    pred = model(tensor)
    detections = non_max_suppression(pred, conf_thres=conf_thres, iou_thres=iou_thres)[0]
    detected_classes = []

    if detections is not None and len(detections):
        detections[:, :4] = scale_boxes(tensor.shape[2:], detections[:, :4], frame.shape).round()
        for det in detections:
            x1, y1, x2, y2, conf, cls = det.tolist()
            cls = int(cls)
            detected_classes.append(cls)
            label = f"{class_name(model, cls)} {conf:.2f}"
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 255), 2)
            cv2.putText(frame, label, (int(x1), max(20, int(y1) - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    return detected_classes, frame


def run_image(model, device, source, args, arm, target_classes):
    frame = cv2.imread(str(source))
    if frame is None:
        raise RuntimeError(f"Could not read image: {source}")

    detected, annotated = detect_frame(model, device, frame, args.imgsz, args.conf, args.iou)
    names = [class_name(model, cls) for cls in detected]
    print(f"Detected: {names if names else 'nothing'}")

    if target_classes.intersection(detected):
        arm.pick_sequence()

    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output), annotated)
        print(f"Saved result to {output}")

    if args.show:
        cv2.imshow("AI Robot", annotated)
        cv2.waitKey(0)
        cv2.destroyAllWindows()


def run_stream(model, device, source, args, arm, target_classes):
    capture_source = int(source) if is_camera_source(source) else source
    cap = cv2.VideoCapture(capture_source, cv2.CAP_DSHOW if is_camera_source(source) else 0)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video source: {source}")

    last_action_at = 0.0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            detected, annotated = detect_frame(model, device, frame, args.imgsz, args.conf, args.iou)
            now = time.time()
            if target_classes.intersection(detected) and now - last_action_at >= args.cooldown:
                arm.pick_sequence()
                last_action_at = now

            if args.show:
                cv2.imshow("AI Robot", annotated)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            elif args.once:
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


def parse_args():
    parser = argparse.ArgumentParser(description="Run underwater object detection and optionally control the robot arm.")
    parser.add_argument("--weights", default=str(DEFAULT_WEIGHTS), help="Path to YOLOv5 weights.")
    parser.add_argument("--source", default="0", help="Image/video path or camera index. Default: 0.")
    parser.add_argument("--device", default="cpu", help="Device for inference, for example cpu or 0.")
    parser.add_argument("--imgsz", type=int, default=640, help="Inference image size.")
    parser.add_argument("--conf", type=float, default=0.25, help="Confidence threshold.")
    parser.add_argument("--iou", type=float, default=0.45, help="NMS IoU threshold.")
    parser.add_argument("--classes", default="0,1,2", help="Class IDs that trigger the arm, comma-separated.")
    parser.add_argument("--port", default="", help="Arduino serial port, for example COM9. Empty means dry run.")
    parser.add_argument("--baud", type=int, default=9600, help="Arduino baud rate.")
    parser.add_argument("--cooldown", type=float, default=5.0, help="Seconds between arm pick sequences.")
    parser.add_argument("--output", default="", help="Optional output image path when --source is an image.")
    parser.add_argument("--show", action="store_true", help="Show OpenCV window.")
    parser.add_argument("--once", action="store_true", help="Process one frame from a stream and exit.")
    return parser.parse_args()


def main():
    args = parse_args()
    weights = Path(args.weights)
    if not weights.exists():
        raise FileNotFoundError(f"Weights not found: {weights}")

    device = select_device(args.device)
    model = DetectMultiBackend(str(weights), device=device)
    model.eval()

    arm = RobotArm(args.port, args.baud)
    target_classes = parse_classes(args.classes)
    source = Path(args.source) if not is_camera_source(args.source) else args.source

    try:
        if isinstance(source, Path) and source.suffix.lower() in IMAGE_EXTENSIONS:
            run_image(model, device, source, args, arm, target_classes)
        else:
            run_stream(model, device, str(source), args, arm, target_classes)
    finally:
        arm.close()


if __name__ == "__main__":
    main()

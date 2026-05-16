import argparse

import cv2


def parse_args():
    parser = argparse.ArgumentParser(description="List available OpenCV camera indexes.")
    parser.add_argument("--max-index", type=int, default=10, help="Highest camera index to check.")
    return parser.parse_args()


def main():
    args = parse_args()
    found = []

    for index in range(args.max_index + 1):
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if cap.isOpened():
            found.append(index)
            print(f"Camera found: {index}")
        cap.release()

    if not found:
        print("No cameras found.")


if __name__ == "__main__":
    main()

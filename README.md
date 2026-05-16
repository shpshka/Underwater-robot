# Underwater Robot

Underwater robot project with:

- Arduino arm controller
- Arduino motor controller
- Python hand-tracking gripper control
- YOLOv5 underwater object detector with trained weights
- STL files for 3D-printed body parts

## Project layout

```text
robot/
  arm_control.ino
  arm_control.py
  motor_control.ino
  requirements-hand.txt

ai/yolov5/
  ai_robot.py
  main.py
  data.yaml
  requirements-ai.txt
  runs/train/exp7/weights/best.pt

cad/stl/
  front_top.stl
  front_bottom.stl
  rear_stacked_4pcs.stl
  main_body_v3.stl
```

## AI setup

Create a fresh virtual environment. Do not commit or reuse archived `.venv` folders.

```powershell
cd ai\yolov5
python -m venv .venv_local
.\.venv_local\Scripts\python -m pip install --upgrade pip setuptools
.\.venv_local\Scripts\pip install -r requirements-ai.txt
```

Dry run on an image, without Arduino:

```powershell
.\.venv_local\Scripts\python ai_robot.py --source path\to\image.jpg --output runs\detect_test\result.jpg
```

Camera run, without Arduino:

```powershell
.\.venv_local\Scripts\python ai_robot.py --source 0 --show
```

Camera run with Arduino arm:

```powershell
.\.venv_local\Scripts\python ai_robot.py --source 0 --show --port COM9
```

## Hand tracking setup

```powershell
cd robot
python -m venv .venv_local
.\.venv_local\Scripts\python -m pip install --upgrade pip setuptools
.\.venv_local\Scripts\pip install -r requirements-hand.txt
```

Dry run:

```powershell
.\.venv_local\Scripts\python arm_control.py --show
```

With Arduino:

```powershell
.\.venv_local\Scripts\python arm_control.py --show --port COM9
```

## Arduino commands

Upload `robot/arm_control.ino` to the arm controller. It supports:

- `grab`
- `release`
- `up`
- `down`
- `home`
- `angle:90`

Upload `robot/motor_control.ino` to the motor controller. It supports:

- `forward`
- `backward`
- `left`
- `right`
- `stop`
- `speed:180`
- `test`

Check and adjust the pin constants in the `.ino` files before wiring.

## Dataset

The trained weights are included. For training/validation, place the dataset at:

```text
dataset/trash_ICRA19/dataset/
  train/
  val/
  test/
```

`ai/yolov5/data.yaml` is configured for that relative location.

## CAD files

Printable STL files are stored in `cad/stl/`. See `cad/README.md` for part names and approximate dimensions.

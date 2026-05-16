#include <Servo.h>

const int FINGER_PIN = 9;
const int LIFT_PIN = 10;
const int WRIST_PIN = 11;

const int FINGER_OPEN = 115;
const int FINGER_CLOSED = 35;
const int LIFT_DOWN = 70;
const int LIFT_UP = 130;
const int WRIST_HOME = 90;

Servo fingerServo;
Servo liftServo;
Servo wristServo;

bool isNumber(String value) {
  if (value.length() == 0) {
    return false;
  }

  for (unsigned int i = 0; i < value.length(); i++) {
    if (!isDigit(value.charAt(i))) {
      return false;
    }
  }
  return true;
}

void writeServo(Servo &servo, int angle) {
  servo.write(constrain(angle, 0, 180));
}

void homeArm() {
  writeServo(fingerServo, FINGER_OPEN);
  writeServo(liftServo, LIFT_DOWN);
  writeServo(wristServo, WRIST_HOME);
}

void handleCommand(String command) {
  command.trim();
  command.toLowerCase();

  if (command.length() == 0) {
    return;
  }

  if (command.startsWith("angle:")) {
    writeServo(fingerServo, command.substring(6).toInt());
  } else if (isNumber(command)) {
    writeServo(fingerServo, command.toInt());
  } else if (command == "grab") {
    writeServo(fingerServo, FINGER_CLOSED);
  } else if (command == "release") {
    writeServo(fingerServo, FINGER_OPEN);
  } else if (command == "up") {
    writeServo(liftServo, LIFT_UP);
  } else if (command == "down") {
    writeServo(liftServo, LIFT_DOWN);
  } else if (command == "home") {
    homeArm();
  } else {
    Serial.print("ERR unknown command: ");
    Serial.println(command);
    return;
  }

  Serial.print("OK ");
  Serial.println(command);
}

void setup() {
  Serial.begin(9600);
  fingerServo.attach(FINGER_PIN);
  liftServo.attach(LIFT_PIN);
  wristServo.attach(WRIST_PIN);
  homeArm();
  Serial.println("READY arm_control");
}

void loop() {
  if (Serial.available() > 0) {
    handleCommand(Serial.readStringUntil('\n'));
  }
}

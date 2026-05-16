const int MOTOR_COUNT = 4;

// Change these pins to match your motor driver wiring.
const int motorPin1[MOTOR_COUNT] = {5, 14, 2, 7};
const int motorPin2[MOTOR_COUNT] = {4, 12, 16, 8};
const int enablePin[MOTOR_COUNT] = {6, 9, 3, 10};

int dutyCycle = 180;

void setMotor(int index, int direction) {
  if (direction > 0) {
    digitalWrite(motorPin1[index], LOW);
    digitalWrite(motorPin2[index], HIGH);
  } else if (direction < 0) {
    digitalWrite(motorPin1[index], HIGH);
    digitalWrite(motorPin2[index], LOW);
  } else {
    digitalWrite(motorPin1[index], LOW);
    digitalWrite(motorPin2[index], LOW);
  }

  analogWrite(enablePin[index], direction == 0 ? 0 : dutyCycle);
}

void stopMotors() {
  for (int i = 0; i < MOTOR_COUNT; i++) {
    setMotor(i, 0);
  }
}

void moveAll(int direction) {
  for (int i = 0; i < MOTOR_COUNT; i++) {
    setMotor(i, direction);
  }
}

void turnLeft() {
  setMotor(0, -1);
  setMotor(1, 1);
  setMotor(2, -1);
  setMotor(3, 1);
}

void turnRight() {
  setMotor(0, 1);
  setMotor(1, -1);
  setMotor(2, 1);
  setMotor(3, -1);
}

void testSequence() {
  Serial.println("TEST forward");
  moveAll(1);
  delay(1500);
  stopMotors();
  delay(500);

  Serial.println("TEST backward");
  moveAll(-1);
  delay(1500);
  stopMotors();
}

void handleCommand(String command) {
  command.trim();
  command.toLowerCase();

  if (command == "forward") {
    moveAll(1);
  } else if (command == "backward") {
    moveAll(-1);
  } else if (command == "left") {
    turnLeft();
  } else if (command == "right") {
    turnRight();
  } else if (command == "stop") {
    stopMotors();
  } else if (command == "test") {
    testSequence();
  } else if (command.startsWith("speed:")) {
    dutyCycle = constrain(command.substring(6).toInt(), 0, 255);
  } else {
    Serial.print("ERR unknown command: ");
    Serial.println(command);
    return;
  }

  Serial.print("OK ");
  Serial.println(command);
}

void setup() {
  for (int i = 0; i < MOTOR_COUNT; i++) {
    pinMode(motorPin1[i], OUTPUT);
    pinMode(motorPin2[i], OUTPUT);
    pinMode(enablePin[i], OUTPUT);
  }

  stopMotors();
  Serial.begin(115200);
  Serial.println("READY motor_control");
}

void loop() {
  if (Serial.available() > 0) {
    handleCommand(Serial.readStringUntil('\n'));
  }
}

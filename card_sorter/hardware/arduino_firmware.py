"""
Arduino 舵机控制固件 (伪代码/参考)
将此代码上传到 Arduino

通过串口接收指令格式: S<channel>,<angle>\n
例如: S1,90  -> 将通道1的舵机转到90度
"""

ARDUINO_SKETCH = """
// card_sorter_servo.ino
// Arduino 端舵机控制固件

#include <Servo.h>

#define NUM_SERVOS 3

// 舵机引脚定义
const int SERVO_PINS[NUM_SERVOS] = {9, 10, 11};  // 进卡、分卡、闸门

Servo servos[NUM_SERVOS];
String inputBuffer = "";

void setup() {
    Serial.begin(9600);
    
    for (int i = 0; i < NUM_SERVOS; i++) {
        servos[i].attach(SERVO_PINS[i]);
        servos[i].write(0);  // 初始位置
    }
    
    Serial.println("READY");
}

void loop() {
    while (Serial.available() > 0) {
        char c = Serial.read();
        
        if (c == '\\n') {
            processCommand(inputBuffer);
            inputBuffer = "";
        } else {
            inputBuffer += c;
        }
    }
}

void processCommand(String cmd) {
    // 格式: S<channel>,<angle>
    if (cmd.startsWith("S")) {
        int commaIndex = cmd.indexOf(',');
        if (commaIndex > 1) {
            int channel = cmd.substring(1, commaIndex).toInt();
            int angle = cmd.substring(commaIndex + 1).toInt();
            
            if (channel >= 0 && channel < NUM_SERVOS && angle >= 0 && angle <= 180) {
                servos[channel].write(angle);
                delay(50);
                Serial.println("OK");
            } else {
                Serial.println("ERR:RANGE");
            }
        } else {
            Serial.println("ERR:FORMAT");
        }
    } else {
        Serial.println("ERR:UNKNOWN");
    }
}
"""

if __name__ == "__main__":
    print("=== Arduino 固件代码 ===")
    print("请将以下代码复制到 Arduino IDE 中上传:")
    print(ARDUINO_SKETCH)

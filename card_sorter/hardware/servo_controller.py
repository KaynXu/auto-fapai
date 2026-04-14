"""
舵机/电机控制模块
控制分卡机构将卡片分拣到不同槽位

支持两种方案:
1. 树莓派 GPIO 直接控制舵机 (RPi.GPIO / pigpio)
2. Arduino 串口通信控制舵机
"""

import time
import logging
from enum import IntEnum

logger = logging.getLogger(__name__)


class ServoChannel(IntEnum):
    """舵机通道定义"""
    FEEDER = 0       # 进卡舵机（推卡到拍照位）
    SORTER = 1       # 分卡舵机（将卡片导向不同槽位）
    GATE = 2         # 闸门舵机（控制出卡口）


class ServoController:
    """
    舵机控制器基类
    子类需实现 _set_angle() 方法
    """

    def __init__(self, slot_angles: dict[int, float]):
        """
        Args:
            slot_angles: 每个槽位对应的舵机角度 {槽位号: 角度}
                         例如 {0: 30, 1: 60, 2: 90, 3: 120, 4: 150}
        """
        self.slot_angles = slot_angles
        self._initialized = False

    def initialize(self):
        """初始化硬件连接"""
        raise NotImplementedError

    def cleanup(self):
        """清理硬件资源"""
        raise NotImplementedError

    def _set_angle(self, channel: int, angle: float):
        """设置舵机角度（子类实现）"""
        raise NotImplementedError

    def feed_card(self):
        """推送一张卡到识别位置"""
        logger.info("推送卡片到识别位置")
        self._set_angle(ServoChannel.FEEDER, 0)
        time.sleep(0.3)
        self._set_angle(ServoChannel.FEEDER, 90)
        time.sleep(0.3)
        self._set_angle(ServoChannel.FEEDER, 0)
        time.sleep(0.2)

    def sort_to_slot(self, slot: int):
        """将卡片分拣到指定槽位"""
        if slot not in self.slot_angles:
            logger.error("无效的槽位号: %d, 可用: %s", slot, list(self.slot_angles.keys()))
            raise ValueError(f"无效槽位: {slot}")

        angle = self.slot_angles[slot]
        logger.info("分卡到槽位 %d (角度 %.1f°)", slot, angle)

        # 1. 转动分卡舵机到目标角度
        self._set_angle(ServoChannel.SORTER, angle)
        time.sleep(0.3)

        # 2. 打开闸门
        self._set_angle(ServoChannel.GATE, 90)
        time.sleep(0.4)

        # 3. 关闭闸门
        self._set_angle(ServoChannel.GATE, 0)
        time.sleep(0.2)

    def __enter__(self):
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()


class RaspberryPiServo(ServoController):
    """树莓派 GPIO PWM 舵机控制"""

    # 默认 GPIO 引脚映射
    DEFAULT_PINS = {
        ServoChannel.FEEDER: 18,   # GPIO 18 (PWM0)
        ServoChannel.SORTER: 12,   # GPIO 12 (PWM1)
        ServoChannel.GATE: 13,     # GPIO 13
    }

    def __init__(self, slot_angles: dict[int, float], gpio_pins: dict | None = None):
        super().__init__(slot_angles)
        self.gpio_pins = gpio_pins or self.DEFAULT_PINS
        self.pwm_instances = {}

    def initialize(self):
        try:
            import RPi.GPIO as GPIO
            self.GPIO = GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)

            for channel, pin in self.gpio_pins.items():
                GPIO.setup(pin, GPIO.OUT)
                pwm = GPIO.PWM(pin, 50)  # 50Hz
                pwm.start(0)
                self.pwm_instances[channel] = pwm

            self._initialized = True
            logger.info("树莓派 GPIO 舵机初始化完成")
        except ImportError:
            raise RuntimeError("RPi.GPIO 未安装，请在树莓派上运行: pip install RPi.GPIO")

    def _set_angle(self, channel: int, angle: float):
        if channel not in self.pwm_instances:
            raise ValueError(f"未初始化的舵机通道: {channel}")
        # 角度转 duty cycle: 0°=2.5%, 180°=12.5%
        duty = 2.5 + (angle / 180.0) * 10.0
        self.pwm_instances[channel].ChangeDutyCycle(duty)
        time.sleep(0.05)
        self.pwm_instances[channel].ChangeDutyCycle(0)  # 防抖

    def cleanup(self):
        for pwm in self.pwm_instances.values():
            pwm.stop()
        if self._initialized:
            self.GPIO.cleanup()
            logger.info("GPIO 已清理")


class ArduinoServo(ServoController):
    """通过串口与 Arduino 通信控制舵机"""

    def __init__(self, slot_angles: dict[int, float],
                 port: str = "/dev/ttyUSB0", baudrate: int = 9600):
        super().__init__(slot_angles)
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None

    def initialize(self):
        import serial
        self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=2)
        time.sleep(2)  # 等待 Arduino 重启
        self._initialized = True
        logger.info("Arduino 串口连接建立: %s @ %d", self.port, self.baudrate)

    def _set_angle(self, channel: int, angle: float):
        if self.serial_conn is None:
            raise RuntimeError("串口未连接")
        # 发送指令格式: "S<channel>,<angle>\n"
        cmd = f"S{channel},{int(angle)}\n"
        self.serial_conn.write(cmd.encode("ascii"))
        # 等待 Arduino 回复 "OK"
        resp = self.serial_conn.readline().decode("ascii").strip()
        if resp != "OK":
            logger.warning("Arduino 响应异常: %s", resp)

    def cleanup(self):
        if self.serial_conn:
            self.serial_conn.close()
            logger.info("Arduino 串口已关闭")

"""
主控制流程
协调摄像头、识别器、舵机，完成自动分卡循环
"""

import time
import logging
import signal
import sys
from pathlib import Path

from hardware.camera import Camera
from hardware.servo_controller import RaspberryPiServo, ArduinoServo
from recognition.card_recognizer import CardRecognizer, CardMatcher
from database.card_db import CardDatabase

logger = logging.getLogger(__name__)


class CardSorterMachine:
    """
    卡牌自动分类机 主控制器

    工作流程:
    1. 进卡舵机推送一张卡到拍照位
    2. 摄像头拍照
    3. OCR 识别卡名/卡号
    4. 查询数据库匹配卡牌信息
    5. 根据分类规则确定目标槽位
    6. 分卡舵机将卡片分拣到目标槽位
    7. 重复
    """

    def __init__(self, config: dict):
        self.config = config
        self._running = False

        # 初始化摄像头
        self.camera = Camera(
            camera_index=config.get("camera_index", 0),
            resolution=tuple(config.get("resolution", [1920, 1080])),
        )

        # 初始化识别器
        self.recognizer = CardRecognizer(
            card_type=config.get("card_type", "yugioh"),
            lang=config.get("ocr_lang", "jpn+eng"),
        )

        # 初始化数据库
        self.db = CardDatabase(config.get("db_path"))

        # 初始化舵机
        slot_angles = config.get("slot_angles", {0: 30, 1: 60, 2: 90, 3: 120, 4: 150})
        # 确保 key 是 int
        slot_angles = {int(k): v for k, v in slot_angles.items()}

        hw_type = config.get("hardware_type", "raspberry_pi")
        if hw_type == "raspberry_pi":
            self.servo = RaspberryPiServo(slot_angles)
        elif hw_type == "arduino":
            self.servo = ArduinoServo(
                slot_angles,
                port=config.get("serial_port", "/dev/ttyUSB0"),
                baudrate=config.get("baudrate", 9600),
            )
        else:
            raise ValueError(f"不支持的硬件类型: {hw_type}")

        self.matcher = None  # 在 start() 中从数据库加载
        self.default_slot = config.get("default_slot", 0)
        self.delay_between_cards = config.get("delay_between_cards", 1.0)

    def start(self):
        """启动分卡机"""
        logger.info("=== 卡牌自动分类机启动 ===")

        # 注册信号处理，优雅退出
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # 初始化各组件
        self.db.connect()
        card_dict = self.db.get_all_cards_dict()
        self.matcher = CardMatcher(card_dict)
        logger.info("已加载 %d 张卡牌数据", len(card_dict))

        self.camera.open()
        self.servo.initialize()

        self._running = True
        cards_sorted = 0

        try:
            while self._running:
                try:
                    result = self._process_one_card()
                    if result:
                        cards_sorted += 1
                        logger.info("已分拣 %d 张卡", cards_sorted)
                except Exception as e:
                    logger.error("处理卡片时出错: %s", e, exc_info=True)
                    # 出错后短暂暂停，避免连续错误
                    time.sleep(2)

                time.sleep(self.delay_between_cards)
        finally:
            self.stop()

        logger.info("=== 分卡完成，共处理 %d 张 ===", cards_sorted)

    def _process_one_card(self) -> bool:
        """处理一张卡片，返回是否成功"""
        # 1. 推卡
        self.servo.feed_card()
        time.sleep(0.3)

        # 2. 拍照
        image = self.camera.capture()

        # 3. 识别
        ocr_result = self.recognizer.recognize(image)
        card_name = ocr_result["name"]
        card_code = ocr_result["code"]

        if not card_code and not card_name:
            logger.warning("未识别到任何信息，卡片送入默认槽位 %d", self.default_slot)
            self.servo.sort_to_slot(self.default_slot)
            return False

        # 4. 匹配数据库
        card_info = None
        if card_code:
            card_info = self.matcher.match_by_code(card_code)
        if card_info is None and card_name:
            card_info = self.matcher.match_by_name(card_name)

        # 5. 确定槽位
        if card_info:
            slot = self.db.get_slot_for_card(card_info)
            matched_name = card_info.get("name", "未知")
            logger.info("匹配成功: %s -> 槽位 %d", matched_name, slot)
        else:
            slot = self.default_slot
            matched_name = "未匹配"
            logger.info("未匹配到数据库, 卡号=%s 卡名=%s -> 默认槽位 %d",
                        card_code, card_name, slot)

        # 6. 分卡
        self.servo.sort_to_slot(slot)

        # 7. 记录历史
        self.db.log_sort(
            card_code=card_code,
            card_name=matched_name,
            recognized_text=f"{card_name}|{card_code}",
            slot_id=slot,
            confidence=card_info.get("match_score", 1.0) if card_info else 0.0,
        )

        return True

    def stop(self):
        """停止分卡机"""
        self._running = False
        self.camera.close()
        self.servo.cleanup()
        self.db.close()
        logger.info("分卡机已停止")

    def _signal_handler(self, signum, frame):
        logger.info("收到退出信号 %s", signum)
        self._running = False


def main():
    """入口函数"""
    import json

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # 加载配置
    config_path = Path(__file__).parent / "config.json"
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    else:
        logger.warning("未找到 config.json，使用默认配置")
        config = {}

    machine = CardSorterMachine(config)
    machine.start()


if __name__ == "__main__":
    main()

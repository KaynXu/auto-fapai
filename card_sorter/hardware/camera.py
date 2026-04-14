"""
摄像头采集模块
支持 USB 摄像头 / 树莓派 CSI 摄像头
"""

import cv2
import time
import logging

logger = logging.getLogger(__name__)


class Camera:
    """摄像头控制类，负责拍照和图像采集"""

    def __init__(self, camera_index: int = 0, resolution: tuple = (1920, 1080)):
        """
        Args:
            camera_index: 摄像头设备号（USB摄像头通常为0）
            resolution: 分辨率 (宽, 高)
        """
        self.camera_index = camera_index
        self.resolution = resolution
        self.cap = None

    def open(self):
        """打开摄像头"""
        self.cap = cv2.VideoCapture(self.camera_index)
        if not self.cap.isOpened():
            raise RuntimeError(f"无法打开摄像头 {self.camera_index}")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        # 让摄像头自动曝光稳定
        time.sleep(0.5)
        logger.info("摄像头已打开: index=%d, resolution=%s", self.camera_index, self.resolution)

    def capture(self):
        """
        拍摄一张照片
        Returns:
            numpy.ndarray: BGR 格式图像
        """
        if self.cap is None or not self.cap.isOpened():
            raise RuntimeError("摄像头未打开，请先调用 open()")
        # 丢弃缓冲帧，获取最新画面
        for _ in range(3):
            self.cap.read()
        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("拍照失败")
        logger.debug("已拍摄一张照片: shape=%s", frame.shape)
        return frame

    def close(self):
        """关闭摄像头"""
        if self.cap and self.cap.isOpened():
            self.cap.release()
            logger.info("摄像头已关闭")

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

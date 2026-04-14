"""
卡牌识别模块
通过 OCR 识别卡片名称/编号，并查询卡牌数据库匹配信息
支持多种 TCG: 游戏王 / 万智牌 / 宝可梦
"""

import cv2
import numpy as np
import pytesseract
import re
import logging

logger = logging.getLogger(__name__)


class CardRecognizer:
    """
    卡牌识别器
    流程: 原图 -> 预处理 -> 裁剪卡名/卡号区域 -> OCR -> 匹配数据库
    """

    # 不同 TCG 卡牌的卡号区域（相对于卡片边框的比例）
    # (y_start%, y_end%, x_start%, x_end%)
    CARD_REGIONS = {
        "yugioh": {
            "name": (0.02, 0.08, 0.05, 0.75),   # 游戏王卡名在最上方
            "code": (0.88, 0.94, 0.02, 0.35),    # 卡号在左下角
        },
        "pokemon": {
            "name": (0.03, 0.09, 0.15, 0.85),
            "code": (0.92, 0.97, 0.55, 0.90),
        },
        "mtg": {
            "name": (0.02, 0.08, 0.05, 0.80),
            "code": (0.92, 0.97, 0.02, 0.35),
        },
    }

    def __init__(self, card_type: str = "yugioh", lang: str = "jpn+eng"):
        """
        Args:
            card_type: 卡牌类型 ("yugioh", "pokemon", "mtg")
            lang: Tesseract OCR 语言包（jpn+eng 支持日文和英文）
        """
        if card_type not in self.CARD_REGIONS:
            raise ValueError(f"不支持的卡牌类型: {card_type}")
        self.card_type = card_type
        self.lang = lang
        self.regions = self.CARD_REGIONS[card_type]

    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """图像预处理：检测卡片轮廓并做透视矫正"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)

        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            logger.warning("未检测到卡片轮廓，使用原图")
            return image

        # 找到最大矩形轮廓（假定为卡片）
        largest = max(contours, key=cv2.contourArea)
        peri = cv2.arcLength(largest, True)
        approx = cv2.approxPolyDP(largest, 0.02 * peri, True)

        if len(approx) == 4:
            card_img = self._perspective_transform(image, approx.reshape(4, 2))
            logger.debug("透视矫正完成")
            return card_img

        logger.warning("未检测到四边形轮廓，使用原图")
        return image

    def _perspective_transform(self, image: np.ndarray, pts: np.ndarray) -> np.ndarray:
        """透视变换，将卡片矫正为标准矩形"""
        rect = self._order_points(pts)
        (tl, tr, br, bl) = rect

        width_a = np.linalg.norm(br - bl)
        width_b = np.linalg.norm(tr - tl)
        max_width = int(max(width_a, width_b))

        height_a = np.linalg.norm(tr - br)
        height_b = np.linalg.norm(tl - bl)
        max_height = int(max(height_a, height_b))

        dst = np.array([
            [0, 0],
            [max_width - 1, 0],
            [max_width - 1, max_height - 1],
            [0, max_height - 1]
        ], dtype="float32")

        M = cv2.getPerspectiveTransform(rect, dst)
        return cv2.warpPerspective(image, M, (max_width, max_height))

    @staticmethod
    def _order_points(pts: np.ndarray) -> np.ndarray:
        """将4个角点排序为 [左上, 右上, 右下, 左下]"""
        rect = np.zeros((4, 2), dtype="float32")
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]
        d = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(d)]
        rect[3] = pts[np.argmax(d)]
        return rect

    def _crop_region(self, card_img: np.ndarray, region_key: str) -> np.ndarray:
        """根据预定义比例裁剪卡片的特定区域"""
        h, w = card_img.shape[:2]
        y1_r, y2_r, x1_r, x2_r = self.regions[region_key]
        y1, y2 = int(h * y1_r), int(h * y2_r)
        x1, x2 = int(w * x1_r), int(w * x2_r)
        return card_img[y1:y2, x1:x2]

    def _ocr_region(self, region_img: np.ndarray) -> str:
        """对裁剪区域执行 OCR"""
        # 放大以提高 OCR 准确率
        scale = 3
        enlarged = cv2.resize(region_img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        gray = cv2.cvtColor(enlarged, cv2.COLOR_BGR2GRAY)
        # 自适应二值化
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                       cv2.THRESH_BINARY, 11, 2)

        config = f"--oem 3 --psm 7 -l {self.lang}"
        text = pytesseract.image_to_string(thresh, config=config).strip()
        return text

    def recognize(self, image: np.ndarray) -> dict:
        """
        识别卡片，返回卡名和卡号

        Args:
            image: BGR 格式原始图像

        Returns:
            {"name": "识别到的卡名", "code": "识别到的卡号", "confidence": 0.0-1.0}
        """
        card_img = self.preprocess(image)

        name_region = self._crop_region(card_img, "name")
        code_region = self._crop_region(card_img, "code")

        name_text = self._ocr_region(name_region)
        code_text = self._ocr_region(code_region)

        # 清理卡号（提取数字和字母的组合）
        code_clean = re.sub(r"[^A-Za-z0-9\-/]", "", code_text)

        logger.info("识别结果 -> 卡名: %s, 卡号: %s", name_text, code_clean)

        return {
            "name": name_text,
            "code": code_clean,
            "raw_name": name_text,
            "raw_code": code_text,
        }


class CardMatcher:
    """
    将 OCR 识别结果与卡牌数据库匹配
    支持模糊匹配以容忍 OCR 误差
    """

    def __init__(self, card_db: dict):
        """
        Args:
            card_db: 卡牌数据库 {卡号: {"name": "卡名", "category": "分类", ...}}
        """
        self.card_db = card_db

    def match_by_code(self, code: str) -> dict | None:
        """精确匹配卡号"""
        code = code.upper().strip()
        if code in self.card_db:
            return self.card_db[code]
        # 尝试去掉连字符后匹配
        normalized = code.replace("-", "").replace("/", "")
        for db_code, info in self.card_db.items():
            if db_code.replace("-", "").replace("/", "") == normalized:
                return info
        return None

    def match_by_name(self, name: str, threshold: float = 0.6) -> dict | None:
        """模糊匹配卡名（基于字符重叠率）"""
        if not name:
            return None
        best_match = None
        best_score = 0.0

        for code, info in self.card_db.items():
            db_name = info.get("name", "")
            score = self._similarity(name, db_name)
            if score > best_score and score >= threshold:
                best_score = score
                best_match = {**info, "code": code, "match_score": score}

        return best_match

    @staticmethod
    def _similarity(a: str, b: str) -> float:
        """简单的字符重叠率相似度"""
        if not a or not b:
            return 0.0
        a_set = set(a.lower())
        b_set = set(b.lower())
        intersection = a_set & b_set
        union = a_set | b_set
        return len(intersection) / len(union) if union else 0.0

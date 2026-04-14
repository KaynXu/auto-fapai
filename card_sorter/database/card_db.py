"""
卡牌数据库管理
使用 SQLite 存储卡牌信息和分类规则
"""

import sqlite3
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "data" / "cards.db"


class CardDatabase:
    """卡牌数据库，存储卡牌信息和分类规则"""

    def __init__(self, db_path: str | Path | None = None):
        self.db_path = Path(db_path) if db_path else DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = None

    def connect(self):
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
        logger.info("数据库连接成功: %s", self.db_path)

    def _create_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS cards (
                code TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                name_jp TEXT,
                name_en TEXT,
                card_type TEXT,
                rarity TEXT,
                set_name TEXT,
                category TEXT DEFAULT 'unknown',
                slot_id INTEGER DEFAULT 0,
                extra_info TEXT
            );

            CREATE TABLE IF NOT EXISTS sort_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_type TEXT NOT NULL,
                rule_value TEXT NOT NULL,
                slot_id INTEGER NOT NULL,
                priority INTEGER DEFAULT 0,
                description TEXT
            );

            CREATE TABLE IF NOT EXISTS sort_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                card_code TEXT,
                card_name TEXT,
                recognized_text TEXT,
                slot_id INTEGER,
                confidence REAL
            );

            CREATE INDEX IF NOT EXISTS idx_cards_name ON cards(name);
            CREATE INDEX IF NOT EXISTS idx_sort_rules_type ON sort_rules(rule_type);
        """)
        self.conn.commit()

    def add_card(self, code: str, name: str, **kwargs):
        """添加一张卡牌"""
        fields = ["code", "name"] + list(kwargs.keys())
        values = [code, name] + list(kwargs.values())
        placeholders = ",".join(["?"] * len(values))
        field_names = ",".join(fields)
        self.conn.execute(
            f"INSERT OR REPLACE INTO cards ({field_names}) VALUES ({placeholders})",
            values,
        )
        self.conn.commit()

    def import_cards_from_json(self, json_path: str):
        """从 JSON 文件批量导入卡牌"""
        with open(json_path, "r", encoding="utf-8") as f:
            cards = json.load(f)
        for card in cards:
            code = card.pop("code")
            name = card.pop("name")
            self.add_card(code, name, **card)
        logger.info("已导入 %d 张卡牌", len(cards))

    def get_card(self, code: str) -> dict | None:
        """根据卡号查询卡牌"""
        row = self.conn.execute("SELECT * FROM cards WHERE code = ?", (code,)).fetchone()
        return dict(row) if row else None

    def search_by_name(self, name: str, limit: int = 10) -> list[dict]:
        """按卡名模糊搜索"""
        rows = self.conn.execute(
            "SELECT * FROM cards WHERE name LIKE ? OR name_jp LIKE ? OR name_en LIKE ? LIMIT ?",
            (f"%{name}%", f"%{name}%", f"%{name}%", limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_all_cards_dict(self) -> dict:
        """获取所有卡牌，返回 {code: {info}} 字典（供 CardMatcher 使用）"""
        rows = self.conn.execute("SELECT * FROM cards").fetchall()
        return {r["code"]: dict(r) for r in rows}

    def add_sort_rule(self, rule_type: str, rule_value: str, slot_id: int,
                      priority: int = 0, description: str = ""):
        """添加分类规则"""
        self.conn.execute(
            "INSERT INTO sort_rules (rule_type, rule_value, slot_id, priority, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (rule_type, rule_value, slot_id, priority, description),
        )
        self.conn.commit()

    def get_slot_for_card(self, card_info: dict) -> int:
        """根据分类规则确定卡片应该进入哪个槽位"""
        rules = self.conn.execute(
            "SELECT * FROM sort_rules ORDER BY priority DESC"
        ).fetchall()

        for rule in rules:
            rule_type = rule["rule_type"]
            rule_value = rule["rule_value"]

            if rule_type == "code_prefix" and card_info.get("code", "").startswith(rule_value):
                return rule["slot_id"]
            elif rule_type == "rarity" and card_info.get("rarity") == rule_value:
                return rule["slot_id"]
            elif rule_type == "card_type" and card_info.get("card_type") == rule_value:
                return rule["slot_id"]
            elif rule_type == "set_name" and card_info.get("set_name") == rule_value:
                return rule["slot_id"]
            elif rule_type == "category" and card_info.get("category") == rule_value:
                return rule["slot_id"]

        # 没有匹配规则，使用卡片自身指定的 slot 或默认 0
        return card_info.get("slot_id", 0)

    def log_sort(self, card_code: str, card_name: str, recognized_text: str,
                 slot_id: int, confidence: float):
        """记录分卡历史"""
        self.conn.execute(
            "INSERT INTO sort_history (card_code, card_name, recognized_text, slot_id, confidence) "
            "VALUES (?, ?, ?, ?, ?)",
            (card_code, card_name, recognized_text, slot_id, confidence),
        )
        self.conn.commit()

    def close(self):
        if self.conn:
            self.conn.close()
            logger.info("数据库已关闭")

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

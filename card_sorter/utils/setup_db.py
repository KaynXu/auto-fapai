"""
数据库初始化工具
导入卡牌数据并设置默认分类规则
"""

import sys
from pathlib import Path

# 确保能找到上级模块
sys.path.insert(0, str(Path(__file__).parent.parent))

from database.card_db import CardDatabase


def setup():
    sample_json = Path(__file__).parent.parent / "data" / "sample_cards.json"

    with CardDatabase() as db:
        # 导入示例数据
        if sample_json.exists():
            db.import_cards_from_json(str(sample_json))
            print(f"已导入示例卡牌数据: {sample_json}")
        else:
            print(f"示例数据文件不存在: {sample_json}")

        # 设置默认分类规则
        db.add_sort_rule("rarity", "UR", slot_id=1, priority=10, description="Ultra Rare -> 槽位1")
        db.add_sort_rule("rarity", "SR", slot_id=1, priority=9, description="Super Rare -> 槽位1")
        db.add_sort_rule("rarity", "R", slot_id=2, priority=5, description="Rare -> 槽位2")
        db.add_sort_rule("rarity", "N", slot_id=0, priority=1, description="Normal -> 槽位0 (默认)")
        print("已设置默认分类规则（按稀有度分）")

        # 显示当前数据库内容
        cards = db.get_all_cards_dict()
        print(f"\n数据库中共有 {len(cards)} 张卡牌:")
        for code, info in cards.items():
            print(f"  {code}: {info['name']} ({info.get('rarity', '?')})")


if __name__ == "__main__":
    setup()

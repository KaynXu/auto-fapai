# TCG 卡牌自动分类机

按卡片名称/编号自动识别并分拣 TCG 卡牌（游戏王/宝可梦/万智牌）。

## 系统架构

```
  ┌─────────┐     ┌──────────┐     ┌──────────┐     ┌─────────┐
  │ 进卡舵机 │ ──> │  摄像头   │ ──> │ OCR识别  │ ──> │ 数据库  │
  │ (送卡)   │     │ (拍照)   │     │ (卡名/号)│     │ (匹配)  │
  └─────────┘     └──────────┘     └──────────┘     └────┬────┘
                                                         │
                                                    ┌────▼────┐
                                                    │ 分类规则 │
                                                    └────┬────┘
                                                         │
                            ┌───────┬───────┬───────┬────▼──┐
                            │槽位0  │槽位1  │槽位2  │槽位3  │ ...
                            │普通卡 │稀有卡 │超稀有 │未识别 │
                            └───────┴───────┴───────┴───────┘
```

## 项目结构

```
card_sorter/
├── main.py                     # 主控制流程
├── config.json                 # 配置文件
├── requirements.txt            # Python 依赖
├── hardware/
│   ├── camera.py               # 摄像头采集
│   ├── servo_controller.py     # 舵机控制（树莓派/Arduino）
│   └── arduino_firmware.py     # Arduino 固件代码
├── recognition/
│   └── card_recognizer.py      # OCR 识别 + 卡牌匹配
├── database/
│   └── card_db.py              # SQLite 卡牌数据库
├── data/
│   └── sample_cards.json       # 示例卡牌数据
└── utils/
    └── setup_db.py             # 数据库初始化工具
```

## 硬件清单

| 物品 | 推荐型号 | 大约价格 | 说明 |
|------|---------|---------|------|
| 主控板 | **树莓派 4B** (4GB) 或 **Arduino Mega** | ¥300-500 | 树莓派运行Python+OpenCV；Arduino控制舵机 |
| 摄像头 | 树莓派 CSI 摄像头 v2 / USB 高清摄像头 | ¥50-150 | 至少 500万像素，自动对焦更佳 |
| 舵机 x3 | **MG996R** (进卡+分卡) + **SG90** (闸门) | ¥15-30/个 | MG996R 扭力大适合推卡 |
| 舵机驱动板 | PCA9685 (16路 PWM) | ¥15-25 | 多路舵机建议用驱动板，减少GPIO占用 |
| 电源 | 5V 3A 开关电源 | ¥20-30 | 舵机需要独立供电，不要用树莓派供电 |
| 结构件 | 亚克力板 / 3D打印件 | ¥50-100 | 卡槽、导轨、固定支架 |
| LED补光灯 | 白光 LED 环形灯 | ¥10-20 | 提高拍照质量 |
| 杜邦线等 | 各种规格 | ¥10-20 | 连接用 |

**总预算约：¥500-900**

## 硬件接线

### 方案A：树莓派直接控制

```
树莓派 GPIO
├── GPIO 18 (PWM0) ──── 进卡舵机(MG996R) 信号线
├── GPIO 12 (PWM1) ──── 分卡舵机(MG996R) 信号线
├── GPIO 13         ──── 闸门舵机(SG90) 信号线
├── GND            ──── 所有舵机 GND (共地)
└── (不要用 GPIO 5V 给舵机供电!)

5V 3A 外接电源
├── VCC ──── 所有舵机 VCC
└── GND ──── 所有舵机 GND + 树莓派 GND (共地)

USB 摄像头 ──── 树莓派 USB 口
```

### 方案B：树莓派 + Arduino

```
树莓派 USB ──(串口)──── Arduino USB

Arduino
├── Pin 9  ──── 进卡舵机 信号线
├── Pin 10 ──── 分卡舵机 信号线
├── Pin 11 ──── 闸门舵机 信号线
└── GND    ──── 舵机 GND

5V 3A 外接电源
├── VCC ──── 所有舵机 VCC
└── GND ──── Arduino GND + 舵机 GND (共地)
```

## 机械结构说明

```
侧视图:

      ┌──────────────────────────┐
      │      卡牌堆放区          │  ← 竖直放置的卡牌堆
      │     ┌──────────┐        │
      │     │ ████████ │        │
      │     │ ████████ │        │
      │     │ ████████ │        │
      │     └────┬─────┘        │
      │          │ 进卡舵机推杆  │  ← MG996R 推出最下面一张
      │     ┌────▼─────┐        │
      │     │  拍照区域  │ ← 摄像头│  ← 顶部固定摄像头，向下拍
      │     └────┬─────┘        │
      │          │ 分卡导轨      │
      │     ┌────▼─────┐        │
      │     │ 分卡舵机   │        │  ← 可转动的挡板/导轨
      │     └─┬──┬──┬──┘        │
      │       │  │  │           │
      │   ┌───▼┐┌▼─┐┌▼──┐      │
      │   │槽0 ││槽1││槽2│ ...  │  ← 分类收纳槽
      │   └────┘└──┘└───┘      │
      └──────────────────────────┘
```

## 快速开始

### 1. 安装依赖

```bash
# 在树莓派上
pip install -r requirements.txt

# 安装 Tesseract OCR 引擎
sudo apt install tesseract-ocr tesseract-ocr-jpn tesseract-ocr-eng
```

### 2. 准备卡牌数据库

```bash
# 导入示例卡牌数据
python utils/setup_db.py
```

### 3. 配置

编辑 `config.json`：
- `card_type`: 卡牌类型 (`"yugioh"` / `"pokemon"` / `"mtg"`)
- `hardware_type`: 硬件方案 (`"raspberry_pi"` / `"arduino"`)
- `slot_angles`: 每个槽位对应的舵机角度
- `camera_index`: 摄像头设备号

### 4. 设定分类规则

```python
from database.card_db import CardDatabase

with CardDatabase() as db:
    # 按稀有度分: UR 和 SR 进槽位1, 其余进槽位0
    db.add_sort_rule("rarity", "UR", slot_id=1, priority=10, description="超稀有")
    db.add_sort_rule("rarity", "SR", slot_id=1, priority=9, description="高稀有")
    
    # 按系列分: LOB 系列进槽位2
    db.add_sort_rule("set_name", "LOB", slot_id=2, priority=5, description="LOB系列")
    
    # 按卡号前缀分
    db.add_sort_rule("code_prefix", "DUEA", slot_id=3, priority=3)
```

### 5. 运行

```bash
python main.py
```

按 `Ctrl+C` 优雅停止。

## 提高识别准确率的建议

1. **补光**：使用 LED 环形灯均匀照亮卡片，避免反光
2. **固定距离**：摄像头到卡片的距离固定在 10-15cm
3. **高分辨率**：至少 1080p，自动对焦摄像头效果更好
4. **数据库覆盖**：确保数据库包含你想分类的所有卡牌数据
5. **考虑用 API**：如果 OCR 不够准，可以改用在线卡牌识别 API 或训练专用模型

## 进阶优化方向

- 用 **YOLOv8** 训练卡牌检测模型，替代 OCR，准确率更高
- 接入 **YGOProDeck API** 自动获取游戏王卡牌数据库
- 添加 **Web 界面**（Flask/FastAPI）实时监控分卡进度
- 使用 **步进电机** 替代舵机，实现更精确的位置控制
- 加装 **红外传感器** 检测卡片是否到位

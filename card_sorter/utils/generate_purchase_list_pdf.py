from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.pdfmetrics import registerFont
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


OUTPUT_PATH = Path(__file__).resolve().parent.parent / "raspberry_pi_purchase_list.pdf"


def build_pdf() -> None:
    registerFont(UnicodeCIDFont("STSong-Light"))

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="CnBody",
            parent=styles["BodyText"],
            fontName="STSong-Light",
            fontSize=10.5,
            leading=16,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="CnTitle",
            parent=styles["Title"],
            fontName="STSong-Light",
            fontSize=22,
            leading=28,
            textColor=colors.HexColor("#111827"),
            spaceAfter=14,
        )
    )
    styles.add(
        ParagraphStyle(
            name="CnHeading",
            parent=styles["Heading2"],
            fontName="STSong-Light",
            fontSize=15,
            leading=20,
            textColor=colors.HexColor("#111827"),
            spaceBefore=10,
            spaceAfter=8,
        )
    )

    doc = SimpleDocTemplate(
        str(OUTPUT_PATH),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    story = []
    story.append(Paragraph("树莓派版卡牌分类机购买清单", styles["CnTitle"]))
    story.append(Paragraph("目标版本：第一版原型机，支持 80-100 张裸卡、4 个槽位、按卡号优先分类。", styles["CnBody"]))
    story.append(Paragraph("建议采购策略：先按“能做出原型”的标准购买，不先追求外观和大容量，优先保证能进卡、能拍照、能识别、能分槽。", styles["CnBody"]))
    story.append(Spacer(1, 6))

    story.append(Paragraph("核心购买清单", styles["CnHeading"]))
    core_rows = [
        ["类别", "建议型号", "数量", "参考价", "备注"],
        ["树莓派主板", "Raspberry Pi 4B 4GB 或 Raspberry Pi 5 4GB", "1", "300-500 元", "第一版够用"],
        ["树莓派电源", "官方电源", "1", "30-80 元", "按 Pi 4 或 Pi 5 规格购买"],
        ["存储卡", "32GB 或 64GB MicroSD，A1/A2", "1", "25-60 元", "系统和程序都够用"],
        ["摄像头", "USB 1080p 自动对焦摄像头，或 Camera Module 3", "1", "60-200 元", "自动对焦更适合识别卡号"],
        ["大扭矩舵机", "MG996R", "2", "20-35 元/个", "一个进卡，一个分卡"],
        ["小型舵机", "SG90", "1", "8-15 元", "做闸门或辅助挡板"],
        ["舵机驱动板", "PCA9685", "1", "15-30 元", "不建议多个舵机直接挂树莓派 GPIO"],
        ["舵机电源", "5V 5A 开关电源", "1", "30-60 元", "舵机独立供电"],
        ["补光灯", "白光 LED 灯条或小环灯", "1", "10-30 元", "会直接影响 OCR 成功率"],
        ["接线材料", "杜邦线、公母线、排线套装", "1 套", "10-25 元", "调试和安装必备"],
        ["固定材料", "螺丝、螺母、铜柱、扎带、热熔胶", "1 套", "15-30 元", "机械装配和走线固定"],
        ["结构材料", "3mm 亚克力板、PVC 板或木板", "1 批", "30-80 元", "做进卡仓、拍照位和收卡槽"],
    ]
    core_table = Table(core_rows, colWidths=[22 * mm, 58 * mm, 14 * mm, 24 * mm, 48 * mm], repeatRows=1)
    core_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "STSong-Light"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("LEADING", (0, 0), (-1, -1), 12),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(core_table)
    story.append(Spacer(1, 10))

    story.append(Paragraph("建议一起买", styles["CnHeading"]))
    extra_rows = [
        ["类别", "建议型号", "数量", "参考价", "备注"],
        ["红外传感器", "红外对射或槽型光耦", "1-2", "10-25 元", "检测是否下卡、是否到位"],
        ["面包板", "大号面包板", "1", "10-20 元", "初期调试更方便"],
        ["万用表", "基础数字万用表", "1", "20-50 元", "查电压和接线故障"],
        ["舵机延长线", "三线舵机延长线", "2-3", "5-15 元", "机械布局更灵活"],
        ["弹簧或配重件", "小压簧、滑块配重", "1 批", "10-20 元", "进卡仓压卡更稳定"],
    ]
    extra_table = Table(extra_rows, colWidths=[22 * mm, 58 * mm, 14 * mm, 24 * mm, 48 * mm], repeatRows=1)
    extra_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "STSong-Light"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("LEADING", (0, 0), (-1, -1), 12),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(extra_table)
    story.append(Spacer(1, 10))

    story.append(Paragraph("最小可开工组合", styles["CnHeading"]))
    min_items = [
        "树莓派 4B 或 5",
        "树莓派电源",
        "32GB MicroSD",
        "USB 自动对焦摄像头",
        "MG996R x2",
        "SG90 x1",
        "PCA9685",
        "5V 5A 舵机电源",
        "杜邦线套装",
        "亚克力板或木板",
    ]
    story.append(
        ListFlowable(
            [ListItem(Paragraph(item, styles["CnBody"])) for item in min_items],
            bulletType="1",
            start="1",
            leftIndent=16,
        )
    )
    story.append(Spacer(1, 10))

    story.append(Paragraph("预算估算", styles["CnHeading"]))
    story.append(Paragraph("首版比较现实的采购区间：600 到 1000 元", styles["CnBody"]))
    story.append(Paragraph("如果你已经有树莓派和摄像头，新增采购通常只要：150 到 350 元", styles["CnBody"]))

    story.append(Paragraph("下单搜索词", styles["CnHeading"]))
    search_terms = [
        "Raspberry Pi 4B 4GB",
        "Raspberry Pi 5 4GB",
        "树莓派官方电源",
        "32G TF卡 A1",
        "USB 1080P 自动对焦摄像头",
        "Raspberry Pi Camera Module 3",
        "MG996R 金属齿舵机",
        "SG90 舵机",
        "PCA9685 舵机驱动板",
        "5V 5A 开关电源",
    ]
    story.append(
        ListFlowable(
            [ListItem(Paragraph(item, styles["CnBody"])) for item in search_terms],
            bulletType="bullet",
            leftIndent=16,
        )
    )
    story.append(Spacer(1, 10))

    story.append(Paragraph("购买提醒", styles["CnHeading"]))
    reminders = [
        "舵机电源不要买太小，建议直接 5V 5A。",
        "摄像头尽量买自动对焦，不然拍卡号容易糊。",
        "多舵机优先配 PCA9685，不建议直接压树莓派 GPIO。",
        "第一版结构材料优先选便宜、好改的材料。",
        "如果买 Raspberry Pi 5，注意电源和散热规格。",
    ]
    story.append(
        ListFlowable(
            [ListItem(Paragraph(item, styles["CnBody"])) for item in reminders],
            bulletType="bullet",
            leftIndent=16,
        )
    )
    story.append(Spacer(1, 8))
    story.append(Paragraph("生成时间：2026年4月7日", styles["CnBody"]))

    doc.build(story)


if __name__ == "__main__":
    build_pdf()
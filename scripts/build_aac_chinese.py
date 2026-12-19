"""Build local Chinese AAC PDFs and previews using figures from supplied PDFs.

Requires reportlab, pypdf, pypdfium2 and Pillow. No network or AI calls.
Original ARASAAC figures keep their attribution and CC BY-NC-SA terms.
"""
import hashlib
import json
import shutil
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "frontend/public/aac-materials"
ORIGINAL = PUBLIC / "originals"
FONT = "AacChinese"
W, H = 841.89, 595.28
INK = "#263E34"
GREEN = "#466B50"

# Source image indices are from the retained PDFs, not remote URLs.
SYMBOLS = [
    ("我", "book", 2, 7), ("你", "book", 2, 17), ("想要", "book", 2, 8),
    ("不要", "book", 2, 6), ("喜欢", "book", 2, 11), ("不喜欢", "book", 8, 7),
    ("帮帮我", "book", 2, 10), ("再来一次", "book", 4, 9), ("结束", "book", 3, 4),
    ("看", "book", 2, 12), ("去", "book", 2, 13), ("做", "book", 2, 9),
    ("打开", "book", 2, 14), ("放进去", "book", 2, 15), ("收好", "book", 2, 16),
    ("拿", "book", 3, 3), ("给", "book", 3, 5), ("可以", "book", 3, 2),
    ("好", "book", 3, 6), ("不对", "book", 2, 6), ("什么", "book", 2, 2),
    ("在哪里", "book", 2, 1), ("谁", "book", 2, 4), ("为什么", "book", 2, 5),
    ("更多", "book", 3, 18), ("一样", "book", 3, 11), ("不一样", "book", 3, 12),
    ("很多", "book", 3, 9), ("全部", "book", 3, 14), ("在里面", "book", 3, 15),
    ("在上面", "book", 3, 16), ("这里", "book", 3, 17),
    ("我有话说", "book", 4, 1), ("我想选", "book", 4, 11),
    ("我需要时间", "book", 4, 8), ("我准备好了", "book", 4, 10),
    ("轮到我", "book", 4, 18), ("我也一样", "book", 4, 12),
    ("想休息", "book", 4, 13), ("想动一动", "book", 4, 16),
    ("想安静一下", "book", 4, 17), ("上厕所", "cards", 2, 7),
    ("肚子饿", "book", 6, 1), ("口渴", "book", 6, 8),
    ("冷", "book", 6, 2), ("热", "book", 6, 9),
    ("开心", "book", 6, 19), ("难过", "book", 6, 4),
    ("害怕", "book", 6, 3), ("担心", "book", 6, 11),
    ("累了", "book", 6, 15), ("生气", "book", 6, 14),
    ("不舒服", "book", 6, 16), ("感到困惑", "book", 6, 7),
    ("有点紧张", "book", 6, 13), ("我很好奇", "book", 6, 18),
    ("太吵了", "book", 7, 3), ("疼", "book", 7, 2),
    ("听不懂", "book", 7, 14), ("我不知道", "book", 7, 16),
    ("我迷路了", "book", 7, 12), ("受伤了", "book", 7, 19),
    ("不想做", "book", 7, 18), ("没睡好", "book", 7, 1),
    ("你好", "book", 9, 1), ("再见", "book", 9, 2),
    ("早上好", "book", 9, 3), ("下午好", "book", 9, 4),
    ("晚安", "book", 9, 5), ("谢谢", "book", 9, 14),
    ("请", "book", 9, 15), ("对不起", "book", 9, 13),
    ("同意", "book", 8, 17), ("不同意", "book", 8, 18),
    ("很有趣", "book", 8, 15), ("不好玩", "book", 8, 12),
    ("太难了", "book", 7, 15), ("很简单", "book", 8, 4),
    ("喝水", "core", 1, 29), ("吃东西", "core", 1, 30),
    ("水", "core", 2, 19), ("买东西", "core", 2, 13),
    ("回家", "cards", 2, 10), ("学校", "cards", 2, 9),
    ("公园", "cards", 2, 11), ("汽车", "cards", 2, 12),
    ("出去", "core", 2, 11), ("洗澡", "core", 3, 19),
    ("看牙医", "core", 3, 7), ("打扫", "core", 3, 13),
    ("踢足球", "core", 3, 5), ("游泳", "core", 3, 12),
    ("吃午饭", "core", 3, 3), ("吃晚饭", "core", 3, 2),
    ("衣服", "core", 3, 18), ("家人", "core", 3, 17),
    ("朋友", "core", 2, 5), ("手机", "core", 2, 4),
    ("好吃", "book", 8, 5), ("生日快乐", "book", 9, 16),
]

CORE = [
    ("起步沟通板", "先熟悉 12 个表达；保留拒绝、求助和结束的机会。", 4,
     "我 你 想要 不要 帮帮我 再来一次 喜欢 不喜欢 想休息 上厕所 喝水 结束"),
    ("扩展核心词板", "按已知访问能力选用；不要求使用者先读字或模仿成人。", 6,
     "我 你 想要 不要 帮帮我 结束 喜欢 不喜欢 更多 我想选 再来一次 想休息 看 去 做 打开 拿 给 什么 在哪里 我不知道 听不懂 我需要时间 这里"),
]
CARDS = [
    ("选择与自主表达", "剪下后保留熟悉词项；不把拒绝当作错误答案。", 4,
     "想要 不要 喜欢 不喜欢 我想选 更多 再来一次 结束 我有话说 我准备好了 我需要时间 不想做"),
    ("求助与身体需要", "先回应身体需要，再确认具体位置或原因。", 4,
     "帮帮我 上厕所 喝水 肚子饿 口渴 想休息 不舒服 疼 太吵了 想安静一下 受伤了 我迷路了"),
    ("感受与情绪", "接受指认、手势、口语等回应，不强行替使用者选择感受。", 4,
     "开心 难过 生气 害怕 担心 累了 冷 热 感到困惑 有点紧张 我很好奇 不舒服"),
    ("课堂与共同活动", "用词卡表达任务中的想法，不只用来发指令。", 4,
     "看 做 打开 拿 给 收好 轮到我 我也一样 听不懂 太难了 很简单 我需要时间"),
    ("生活与社区", "真实外出须沿用学校安排和成人陪同；求助词始终可访问。", 4,
     "吃东西 喝水 洗澡 打扫 回家 学校 公园 汽车 买东西 看牙医 帮帮我 我迷路了"),
    ("社交与分享", "在真实互动中示范；不要求每次示范后立即模仿。", 4,
     "你好 再见 早上好 谢谢 请 对不起 同意 不同意 很有趣 不好玩 好吃 生日快乐"),
]
ANCHORS = "我 想要 不要 帮帮我"
BOOK = [
    ("我的常用表达", "从熟悉的词开始，结合动作或指认表达。", 4,
     ANCHORS + " 喜欢 不喜欢 更多 再来一次 结束 我有话说 我想选 我需要时间"),
    ("我想做什么", "按意图示范一至两个词；不替使用者决定。", 4,
     ANCHORS + " 看 去 做 打开 拿 给 放进去 收好"),
    ("课堂和轮流", "说出准备、难度和求助，不以完成任务换取沟通机会。", 4,
     ANCHORS + " 我准备好了 轮到我 我也一样 听不懂 我不知道 太难了 很简单 想动一动"),
    ("身体需要", "表达不适时及时回应；这些词不能替代医疗评估。", 4,
     ANCHORS + " 肚子饿 口渴 上厕所 想休息 冷 热 疼 不舒服"),
    ("我的感受", "感受没有标准答案，可以拒绝回答或暂停。", 4,
     ANCHORS + " 开心 难过 生气 害怕 担心 累了 感到困惑 有点紧张"),
    ("日常生活", "以个人实际生活为准；替换不熟悉的动作或词汇。", 4,
     ANCHORS + " 吃东西 喝水 洗澡 打扫 吃午饭 吃晚饭 衣服 家人"),
    ("出去和求助", "不表示具备独立外出能力；遇到不确定情况找约定成人。", 4,
     ANCHORS + " 回家 学校 公园 汽车 买东西 看牙医 我迷路了 受伤了"),
    ("交流与分享", "可与伙伴分享喜好，也可表达不同意见。", 4,
     ANCHORS + " 你好 再见 谢谢 请 对不起 同意 不同意 朋友"),
    ("我想问一问", "交流伙伴可读出词项、确认意图并给予回答。", 4,
     ANCHORS + " 什么 在哪里 谁 为什么 一样 不一样 全部 这里"),
]


def label(c, x, y, text, size=14, color=INK):
    c.setFillColor(colors.HexColor(color))
    c.setFont(FONT, size)
    c.drawString(x, y, text)


def wrapped(c, x, y, text, width, size=11, leading=18):
    line = ""
    for ch in text:
        if pdfmetrics.stringWidth(line + ch, FONT, size) > width:
            label(c, x, y, line, size)
            y -= leading
            line = ""
        line += ch
    if line:
        label(c, x, y, line, size)
    return y - leading


def header(c, title, subtitle, index, total):
    c.setFillColor(colors.white)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    label(c, 32, H - 37, title, 24)
    label(c, 32, H - 60, subtitle, 10)
    label(c, W - 105, H - 36, f"{index} / {total}", 12, GREEN)


def footer(c):
    label(c, 32, 26, "图形：Sergio Palao / ARASAAC（阿拉贡政府）  arasaac.org  |  CC BY-NC-SA", 8, "#64776C")
    label(c, 32, 13, "中文词项与排版：本项目适配版  |  非商业使用、署名、相同方式共享  |  不代表已完成个体化评估", 8, "#64776C")


def grid(c, page, symbols):
    words = page["words"]
    cols = page["columns"]
    rows = (len(words) + cols - 1) // cols
    gap = 8
    cw = (W - 64 - gap * (cols - 1)) / cols
    ch = (H - 130 - gap * (rows - 1)) / rows
    for i, word in enumerate(words):
        x, y = 32 + (i % cols) * (cw + gap), H - 86 - (i // cols + 1) * ch - (i // cols) * gap
        c.setStrokeColor(colors.HexColor("#B7C8BA"))
        c.setLineWidth(.75)
        c.setFillColor(colors.HexColor("#F2F6EF" if word in ANCHORS.split() else "#FFFFFF"))
        c.roundRect(x, y, cw, ch, 5, stroke=1, fill=1)
        image = symbols[word]["path"]
        c.drawImage(ImageReader(str(image)), x + 12, y + 34, width=cw - 24, height=ch - 46,
                    preserveAspectRatio=True, anchor="c", mask="auto")
        size = min(21 if cols == 4 else 17, (cw - 16) / len(word))
        c.setFont(FONT, size)
        c.setFillColor(colors.HexColor(INK))
        c.drawCentredString(x + cw / 2, y + 13, word)


def guide(c, kind):
    entries = [
        ("先确认怎么表达", "与熟悉使用者的人核对视觉、动作和理解方式。图形含义需要共同学习；如果当前版面难访问，可遮挡不需要的格子、减少同时呈现的数量或使用实物。"),
        ("伙伴先示范，再等待", "在真实活动中，一边自然说话，一边指向一至两个词。给予回应时间，接受口语、指认、手势和其他已知方式；不抓手强迫指认，不要求每次跟读。"),
        ("确认意思并回应", "不清楚时先确认“你是想要这个吗”。拒绝、求助、休息和结束都是有效表达；不要扣留食物、饮水、厕所或必要休息来迫使沟通。"),
        ("保持熟悉词的位置", "沟通本每页顶部保留“我、想要、不要、帮帮我”。按需要翻到主题页，不要求机械走完所有页；已有沟通系统优先沿用，不随意打乱熟悉版面。"),
        ("打印与个人适配", "A4 横向、实际大小打印。词卡可沿格线裁剪并由成人做好圆角；装订时不挡图形和文字。可添加个人照片、名字或常去地点，但不要公开儿童身份资料。"),
        ("记录实际效果", "观察使用者是否能找到词项、表达是否被理解、需要什么额外帮助。常规 AAC 支持与针对答案的额外提示分别记录；这些材料不是能力测验或医疗建议。"),
    ]
    y = H - 100
    for title, body in entries:
        label(c, 38, y, title, 15, GREEN)
        y = wrapped(c, 38, y - 22, body, W - 90, 11, 16) - 14


def pages(spec):
    return [{"title": a, "description": b, "columns": n, "words": s.split(), "kind": "grid"}
            for a, b, n, s in spec]


def main():
    ORIGINAL.mkdir(parents=True, exist_ok=True)
    originals = {"core": "core-board.pdf", "cards": "communication-cards.pdf", "book": "communication-book.pdf"}
    for file in originals.values():
        target = ORIGINAL / file
        if not target.exists():
            shutil.copy2(PUBLIC / file, target)
    readers = {k: PdfReader(ORIGINAL / name) for k, name in originals.items()}
    symbols = {}
    symbol_dir = PUBLIC / "symbols"
    symbol_dir.mkdir(exist_ok=True)
    image_cache = {}
    for i, (word, source, page, index) in enumerate(SYMBOLS, 1):
        # Original images may use transparency; composite onto white for reliable PDF rendering.
        cache_key = (source, page)
        if cache_key not in image_cache:
            image_cache[cache_key] = list(readers[source].pages[page - 1].images)
        image = image_cache[cache_key][index].image.convert("RGBA")
        white = Image.new("RGBA", image.size, "white")
        white.alpha_composite(image)
        path = symbol_dir / f"symbol-{i:03}.png"
        white.convert("RGB").save(path)
        symbols[word] = {"label": word, "image": f"/aac-materials/symbols/{path.name}",
                         "path": path, "origin": {"file": originals[source], "page": page, "imageIndex": index}}
    chinese_font = Path("C:/Windows/Fonts/simhei.ttf")
    if chinese_font.exists():
        pdfmetrics.registerFont(TTFont(FONT, str(chinese_font)))
    else:
        # Fallback for non-Windows builders; verify the printed result on the target device.
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        global_font = globals()
        global_font["FONT"] = "STSong-Light"
    definitions = [
        ("core", "核心词沟通板", "从 12 格起步到 24 格扩展，表达选择、拒绝与求助。", "graph", pages(CORE), "核心词沟通板（中文版）.pdf"),
        ("cards", "表达卡与选择卡", "六组中文场景词卡，可裁剪、组合和随身使用。", "check", pages(CARDS), "表达卡与选择卡（中文版）.pdf"),
        ("book", "多页沟通本", "九个主题页，固定常用词位置，按情境翻页沟通。", "book", pages(BOOK), "多页沟通本（中文版）.pdf"),
    ]
    catalog = []
    for ident, title, description, icon, content, filename in definitions:
        content.append({"title": "交流伙伴使用说明", "description": "请先熟悉使用方式，再结合个人需要选用。", "kind": "guide", "words": [], "columns": 1})
        target = PUBLIC / originals[ident]
        c = canvas.Canvas(str(target), pagesize=(W, H), pageCompression=1)
        c.setTitle(title + " 中文适配版")
        c.setAuthor("本项目中文适配；图形 Sergio Palao / ARASAAC")
        c.setSubject("AAC 辅助与替代沟通；CC BY-NC-SA；中文词项与打印版式")
        for index, page in enumerate(content, 1):
            header(c, title + "  |  " + page["title"], page["description"], index, len(content))
            grid(c, page, symbols) if page["kind"] == "grid" else guide(c, ident)
            footer(c)
            c.showPage()
        c.save()
        doc = pdfium.PdfDocument(str(target))
        previews = []
        directory = PUBLIC / "previews" / ident
        directory.mkdir(parents=True, exist_ok=True)
        for i in range(len(doc)):
            page = doc[i]
            bitmap = page.render(scale=1.5)
            image = bitmap.to_pil()
            image.save(directory / f"page-{i + 1}.png", optimize=True)
            previews.append(f"/aac-materials/previews/{ident}/page-{i + 1}.png")
            bitmap.close()
            page.close()
        doc.close()
        catalog.append({"id": ident, "title": title, "description": description, "icon": icon,
                        "file": f"/aac-materials/{originals[ident]}", "filename": filename,
                        "pages": len(content), "startPage": 1,
                        "note": f"简体中文 · {len(content)} 页 · 图形配词项 · A4 横向打印",
                        "previews": previews, "contents": content,
                        "source": "https://arasaac.org/", "license": "CC BY-NC-SA",
                        "sha256": hashlib.sha256(target.read_bytes()).hexdigest()})
    (PUBLIC / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "frontend/src/features/aac/materials.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    metadata = [{k: v for k, v in value.items() if k != "path"} for value in symbols.values()]
    (PUBLIC / "symbols.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated 3 Chinese PDFs, {sum(x['pages'] for x in catalog)} page previews and {len(symbols)} symbols.")


if __name__ == "__main__":
    main()

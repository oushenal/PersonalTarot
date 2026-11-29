# -*- coding: utf-8 -*-
"""Build card reading copy from the user-supplied book text.

Only analysis/interpretation paragraphs are kept; anecdote sentences are
removed. The output is a JS module consumed by src/data/cards.js.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "references" / "source" / "book" / "book-text.txt"
OUT = ROOT / "src" / "data" / "card-text.js"

MAJORS = [
    "愚人", "魔术师", "女教皇", "女皇", "皇帝", "教皇", "恋人", "战车",
    "力量", "隐士", "命运之轮", "正义", "悬吊者", "死亡", "节制", "魔鬼",
    "高塔", "星星", "月亮", "太阳", "审判", "世界",
]
RANKS = ["王牌", "二", "三", "四", "五", "六", "七", "八", "九", "十",
         "侍卫", "骑士", "皇后", "国王"]
SUITS = [("wands", "权杖"), ("cups", "圣杯"), ("swords", "宝剑"),
         ("pentacles", "五角星")]

CARDS = [(f"major-{i:02d}", n) for i, n in enumerate(MAJORS)]
for suit, book_suit in SUITS:
    for i, rank in enumerate(RANKS, 1):
        CARDS.append((f"{suit}-{i:02d}", f"{book_suit}{rank}"))

def norm(s):
    return re.sub(r"\s+", "", s)

def is_heading(line, name):
    n = re.sub(r"^\d+", "", norm(line))
    n = re.sub(r"^[.、]", "", n)
    if not n.startswith(norm(name)):
        return False
    if len(n) > 40:
        return False
    # Major headings carry an English parenthetical; minor headings are bare.
    return "（" in n or n == norm(name)

def clean_lines(lines):
    out = []
    for line in lines:
        line = line.strip()
        if not line:
            out.append("")
            continue
        if line.startswith("===== PAGE") or line in {"大 阿 尔 克 纳 牌"}:
            continue
        out.append(line)
    return out

def reflow(lines):
    """Join hard-wrapped lines, then split into readable paragraphs."""
    text = "".join(lines)
    text = re.sub(r"\s+", "", text)
    # sentence split, keep punctuation
    sentences = re.findall(r"[^。！？!?]+[。！？!?]?", text)
    out = []
    for s in sentences:
        s = s.strip()
        if len(s) < 3:
            continue
        out.append(s)
    return out

EXAMPLE = re.compile(
    r"顾客|个案|例子|举例|例如|比如|譬如|有一次|有一回|我帮|我告诉|我认识|"
    r"我的朋友|我的一个|一名|一位|几位|几年前|那天|于是她|于是他|我的一个|"
    r"曾经有|有一个|案例|当事人|多年前|来访者|这名|那位|这位|"
    r"室友|前夫|丈夫|妻子|珍娜|罗伯|朱莉|艾米|布莱恩|凯文|罗伯特|威廉|查理|"
    r"莎拉|海伦|乔治|卡门|尼尔|大卫|玛丽|约翰|苏珊|保罗|彼得|杰克|露西|安娜|麦克|汤姆|琳达|凯瑟琳|史蒂夫|"
    r"你们俩|你到底|你有没有|有一天|后来她|后来他|阿伦|阿德|小慧|小美|小芳|小玲|志明|春娇|"
    r"过去|当时|那时|后来|于是|最近|前阵子|前些日子|有一天|曾经|多年前|几年前|那天"
)
FIRST_PERSON = re.compile(r"我(?!们)")
DIALOGUE = re.compile(r"[“”\"]")
NARRATIVE = re.compile(r"她(说|问|告诉|觉得|决定|开始|后来|当时)|他(说|问|告诉|觉得|决定|开始|后来|当时)")

def keep_sentence(s):
    s = s.strip()
    if len(s) < 6:
        return False
    if not s.endswith(("。", "！", "？", "”")):
        return False
    if EXAMPLE.search(s) or FIRST_PERSON.search(s) or NARRATIVE.search(s):
        return False
    # The book's case studies are often a quoted exchange; no dialogue in the
    # site copy, even when the quote has no speech verb.
    if DIALOGUE.search(s):
        return False
    if re.search(r"客人|饭店|买主|签约|劳斯莱斯|村民|警察|纽约|巴黎|度假", s):
        return False
    return True

def build_text(parts):
    sentences = reflow(parts)
    kept = [s for s in sentences if keep_sentence(s)]
    return paragraphs(kept, 3)

def paragraphs_from_blocks(text):
    blocks = re.split(r"\n\s*\n", text)
    kept = [b for b in (keep_block(b) for b in blocks) if b]
    return "\n\n".join(kept)

def drop_examples(sentences):
    # Kept for compatibility with older passes; block filtering is preferred.
    return sentences

def paragraphs(sentences, per=2):
    chunks = []
    for i in range(0, len(sentences), per):
        chunk = "".join(sentences[i:i + per]).strip()
        if chunk:
            chunks.append(chunk)
    return "\n\n".join(chunks)

def section_text(block, start_marker, end_markers):
    start = None
    for i, line in enumerate(block):
        if norm(line).startswith(norm(start_marker)):
            start = i + 1
            break
    if start is None:
        return ""
    end = len(block)
    for i in range(start, len(block)):
        n = norm(block[i])
        if any(n.startswith(norm(m)) for m in end_markers):
            end = i
            break
    return "\n".join(clean_lines(block[start:end]))

def strip_later_cards(text, name):
    """A few PDF headings are swallowed by the previous card; cut them."""
    stop = len(text)
    for _, other in CARDS:
        if other == name:
            continue
        idx = text.find(other)
        if idx > 40:
            stop = min(stop, idx)
    if stop < len(text):
        text = text[:stop]
        # Do not leave a half sentence when the next card heading was cut.
        text = re.sub(r"[^。！？]*$", "", text)
    return text.strip()

def main():
    lines = BOOK.read_text(encoding="utf-8").splitlines()
    found = {}
    for i, line in enumerate(lines):
        if i < 200:
            continue
        for cid, name in CARDS:
            if is_heading(line, name):
                # TOC entries come first; the body heading is the last clean
                # occurrence of the card name.
                found[cid] = (i, name)
                break
    headings = sorted((pos, cid, name) for cid, (pos, name) in found.items())

    result = {}
    for idx, (start, cid, name) in enumerate(headings):
        end = headings[idx + 1][0] if idx + 1 < len(headings) else len(lines)
        block = lines[start + 1:end]
        big = section_text(block, "大体上的意义", ["两性关系上的意义", "倒立的" + name])
        romance = section_text(block, "两性关系上的意义", ["倒立的" + name])
        rev = section_text(block, "倒立的" + name, [])
        up = strip_later_cards(build_text("\n".join([big, romance])), name)
        rv = strip_later_cards(build_text(rev), name)
        if not up:
            up = "这张牌在书中的分析段落暂未提取到。可以先看牌面，再回到问题本身。"
        result[cid] = {"name": name, "upright": up, "reversed": rv or up}

    js = "// Generated by scripts/build_book_text.py from the user-supplied book.\n"
    js += "export const CARD_TEXT = " + json.dumps(result, ensure_ascii=False, indent=2) + ";\n"
    OUT.write_text(js, encoding="utf-8")
    print(f"cards={len(result)} bytes={OUT.stat().st_size}")
    for cid in ["major-00", "major-01", "wands-01", "cups-03", "pentacles-01"]:
        r = result.get(cid)
        print(cid, len(r["upright"]), len(r["reversed"]))
        print(r["upright"][:120].replace("\\n", " / "))

if __name__ == "__main__":
    main()
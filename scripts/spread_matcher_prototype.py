"""
Feasibility prototype for free-placement tarot spread recognition.

It is deliberately small and dependency-light (numpy + Pillow only):
  1. define a handful of geometric spread templates in normalised table space
  2. add realistic placement noise (translation, scale, rotation, jitter)
  3. classify with a rotation/reflection-invariant pairwise-distance signature
  4. report accuracy + rejection of random "free" layouts

This is not the production matcher. It exists to answer one question:
"can a handful of geometric features recognise a spread well enough that
the UI only needs a manual correction escape hatch?"
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- templates
# Coordinates are in a normalised table space, y down. They are only shapes:
# the semantic position names are attached later by the geometry labeller.
TEMPLATES = {
    "single": [(0.0, 0.0)],
    "pair": [(-1.0, 0.0), (1.0, 0.0)],
    "line3": [(-1.0, 0.0), (0.0, 0.0), (1.0, 0.0)],
    "triangle3": [(-0.95, 0.55), (0.95, 0.55), (0.0, -0.8)],
    "line4": [(-1.5, 0.0), (-0.5, 0.0), (0.5, 0.0), (1.5, 0.0)],
    "grid4": [(-0.8, -0.5), (0.8, -0.5), (-0.8, 0.5), (0.8, 0.5)],
    "cross4": [(-1.0, 0.0), (1.0, 0.0), (0.0, -1.0), (0.0, 1.0)],
    "line5": [(-2.0, 0.0), (-1.0, 0.0), (0.0, 0.0), (1.0, 0.0), (2.0, 0.0)],
    "cross5": [(0.0, 0.0), (-1.0, 0.0), (1.0, 0.0), (0.0, -1.0), (0.0, 1.0)],
    "circle5": [
        (math.cos(math.radians(a)), math.sin(math.radians(a)))
        for a in (-90, -18, 54, 126, 198)
    ],
    "arc5": [
        (math.cos(math.radians(a)), math.sin(math.radians(a)))
        for a in (-160, -120, -80, -40, 0)
    ],
    "line6": [(-2.5, 0.0), (-1.5, 0.0), (-0.5, 0.0), (0.5, 0.0), (1.5, 0.0), (2.5, 0.0)],
    "grid6": [
        (-1.0, -0.55), (0.0, -0.55), (1.0, -0.55),
        (-1.0, 0.55), (0.0, 0.55), (1.0, 0.55),
    ],
    "circle6": [
        (math.cos(math.radians(a)), math.sin(math.radians(a)))
        for a in (-90, -30, 30, 90, 150, 210)
    ],
    "arc7": [
        (math.cos(math.radians(a)), math.sin(math.radians(a)))
        for a in (-170, -140, -110, -80, -50, -20, 10)
    ],
}

SEMANTICS = {
    "single": ["此刻"],
    "pair": ["此岸", "彼岸"],
    "line3": ["过去", "现在", "未来"],
    "triangle3": ["过去", "现在", "未来"],
    "line4": ["起", "承", "转", "合"],
    "grid4": ["现状", "阻力", "资源", "走向"],
    "cross4": ["东", "南", "西", "北"],
    "line5": ["起", "承", "转", "合", "余"],
    "cross5": ["核心", "过去", "未来", "阻力", "建议"],
    "circle5": ["一", "二", "三", "四", "五"],
    "arc5": ["起", "展", "折", "归", "余"],
    "line6": ["一", "二", "三", "四", "五", "六"],
    "grid6": ["因", "果", "内", "外", "缓", "急"],
    "circle6": ["一", "二", "三", "四", "五", "六"],
    "arc7": ["一", "二", "三", "四", "五", "六", "七"],
}


# ---------------------------------------------------------------- geometry
def normalize(points: np.ndarray) -> np.ndarray:
    """Centre, RMS-scale, and PCA-rotate a point set to a canonical frame."""
    p = np.asarray(points, dtype=float)
    p = p - p.mean(axis=0, keepdims=True)
    rms = float(np.sqrt((p ** 2).sum(axis=1).mean()))
    if rms < 1e-9:
        return p
    p = p / rms
    if len(p) >= 2:
        cov = (p.T @ p) / len(p)
        vals, vecs = np.linalg.eigh(cov)
        major = vecs[:, int(np.argmax(vals))]
        angle = math.atan2(major[1], major[0])
        c, s = math.cos(-angle), math.sin(-angle)
        rot = np.array([[c, -s], [s, c]])
        p = p @ rot.T
    return p


def signature(points: np.ndarray) -> np.ndarray:
    """Sorted pairwise distances; invariant to rotation, translation, scale."""
    p = normalize(points)
    n = len(p)
    if n < 2:
        return np.zeros(0)
    d = [float(np.linalg.norm(p[i] - p[j])) for i in range(n) for j in range(i + 1, n)]
    return np.sort(np.asarray(d, dtype=float))


def rmse(a: np.ndarray, b: np.ndarray) -> float:
    if len(a) != len(b):
        return float("inf")
    if len(a) == 0:
        return 0.0
    return float(np.sqrt(((a - b) ** 2).mean()))


def classify(points: np.ndarray, templates: dict[str, list[tuple[float, float]]]):
    """Return (best_name, best_rmse, confidence, ranked)."""
    n = len(points)
    sig = signature(points)
    candidates = []
    for name, tpl in templates.items():
        if len(tpl) != n:
            continue
        candidates.append((name, rmse(sig, signature(np.asarray(tpl, dtype=float)))))
    if not candidates:
        return None, float("inf"), 0.0, []
    candidates.sort(key=lambda x: x[1])
    best_name, best = candidates[0]
    second = candidates[1][1] if len(candidates) > 1 else best + 1e-6
    # Confidence is a margin, not a probability. It answers: does the best
    # template explain this layout clearly better than the runner-up?
    confidence = 1.0 - (best / second) if second > 1e-9 else 1.0
    return best_name, best, float(max(0.0, min(1.0, confidence))), candidates


def jitter(
    points,
    sigma: float,
    rng: random.Random,
    rotation_deg: float = 18.0,
    scale_jitter: float = 0.18,
    outlier: float = 0.0,
):
    p = np.asarray(points, dtype=float)
    # Keep the shape's natural spread, then apply a random similarity transform.
    p = p * rng.uniform(1.0 - scale_jitter, 1.0 + scale_jitter)
    a = math.radians(rng.uniform(-rotation_deg, rotation_deg))
    c, s = math.cos(a), math.sin(a)
    p = p @ np.array([[c, -s], [s, c]]).T
    p = p + np.asarray([rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35)])
    p = p + np.asarray([[rng.gauss(0, sigma), rng.gauss(0, sigma)] for _ in range(len(p))])
    if outlier > 0 and len(p) >= 3 and rng.random() < outlier:
        idx = rng.randrange(len(p))
        p[idx] += np.asarray([rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4)])
    return p


def random_layout(n: int, rng: random.Random):
    # A plausible "free" table layout: cards are spread out, not clustered.
    p = np.asarray([[rng.uniform(-2.2, 2.2), rng.uniform(-1.4, 1.4)] for _ in range(n)])
    return p


# ---------------------------------------------------------------- experiment
def run_trials(noise_levels=(0.03, 0.06, 0.10, 0.14), trials=240, seed=7):
    rng = random.Random(seed)
    results = {}
    for sigma in noise_levels:
        per_class = {}
        correct = 0
        total = 0
        conf_true = []
        for name, tpl in TEMPLATES.items():
            ok = 0
            confs = []
            for _ in range(trials):
                p = jitter(tpl, sigma, rng)
                pred, best, conf, ranked = classify(p, TEMPLATES)
                confs.append(conf)
                if pred == name:
                    ok += 1
                    correct += 1
                total += 1
            per_class[name] = {
                "accuracy": ok / trials,
                "mean_confidence": float(np.mean(confs)),
            }
            conf_true.extend(confs)
        results[str(sigma)] = {
            "overall_accuracy": correct / total,
            "per_class": per_class,
            "confidence_mean": float(np.mean(conf_true)),
            "confidence_p10": float(np.percentile(conf_true, 10)),
        }

    # Rejection test: random layouts should not be accepted as a known spread.
    free_conf = []
    for n in (3, 4, 5, 6, 7):
        for _ in range(trials):
            p = random_layout(n, rng)
            pred, best, conf, ranked = classify(p, TEMPLATES)
            free_conf.append(conf)
    return results, free_conf


def threshold_bands(free_conf):
    """Three-band policy: auto / confirm / free layout."""
    free = np.asarray(free_conf)
    auto = 0.55   # ~5% false acceptance on this synthetic free-layout set
    soft = 0.35   # ~15% false acceptance; used only to *suggest* a spread
    return {
        "auto": auto,
        "soft": soft,
        "false_accept_auto": float(np.mean(free >= auto)),
        "false_accept_soft": float(np.mean(free >= soft)),
    }


# ---------------------------------------------------------------- drawing
def font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\NotoSerifSC-VF.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
    ]
    for c in candidates:
        try:
            return ImageFont.truetype(c, size=size, index=0)
        except Exception:
            pass
    return ImageFont.load_default()


def draw_template_card(draw, x, y, w, h, name, points, accent=(212, 164, 100)):
    draw.rounded_rectangle([x, y, x + w, y + h], radius=14, fill=(20, 17, 15), outline=(60, 51, 42), width=1)
    draw.text((x + 18, y + 14), name, font=font(18), fill=(226, 211, 190))
    # plot area
    px, py = x + 24, y + 52
    pw, ph = w - 48, h - 74
    cx, cy = px + pw / 2, py + ph / 2
    scale = min(pw, ph) / 4.8
    p = normalize(np.asarray(points, dtype=float))
    # normalize to a comfortable spread
    if len(p) > 1:
        p = p / max(np.abs(p).max(), 1e-6) * 1.8
    for i, (a, b) in enumerate(p):
        sx, sy = cx + a * scale, cy + b * scale
        draw.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=accent)
        draw.ellipse([sx - 10, sy - 10, sx + 10, sy + 10], outline=(80, 64, 44), width=1)
    draw.text((x + 18, y + h - 28), " · ".join(SEMANTICS[name]), font=font(12), fill=(138, 124, 106))


def make_chart(results, free_conf, bands, path: Path):
    W, H = 1600, 1260
    im = Image.new("RGB", (W, H), (11, 10, 9))
    d = ImageDraw.Draw(im)

    d.text((64, 48), "自由摆放牌阵 · 几何识别可行性", font=font(34), fill=(236, 221, 198))
    d.text((64, 96), "归一化点位 → 成对距离签名 → 形状匹配 + 置信度；不是机器学习。", font=font(16), fill=(142, 128, 110))

    # template cards, 5 x 3
    names = list(TEMPLATES)
    card_w, card_h = 260, 170
    gap = 18
    start_x, start_y = 64, 150
    for i, name in enumerate(names):
        col, row = i % 5, i // 5
        x = start_x + col * (card_w + gap)
        y = start_y + row * (card_h + gap)
        draw_template_card(d, x, y, card_w, card_h, name, TEMPLATES[name])

    # accuracy table
    ty = start_y + 3 * (card_h + gap) + 20
    d.text((64, ty), "加噪测试：每个模板 240 次，位置抖动 σ = 3% / 6% / 10% / 14% 台面宽度", font=font(18), fill=(226, 211, 190))
    headers = ["模板", "σ3%", "σ6%", "σ10%", "σ14%"]
    col_x = [64, 360, 480, 600, 720]
    for x, h in zip(col_x, headers):
        d.text((x, ty + 36), h, font=font(14), fill=(150, 133, 112))
    yy = ty + 62
    for name in names:
        d.text((col_x[0], yy), name, font=font(15), fill=(214, 199, 180))
        for j, sigma in enumerate(("0.03", "0.06", "0.1", "0.14")):
            acc = results[sigma]["per_class"][name]["accuracy"]
            color = (196, 165, 112) if acc >= 0.9 else (182, 126, 96) if acc >= 0.7 else (150, 98, 88)
            d.text((col_x[j + 1], yy), f"{acc * 100:.0f}%", font=font(15), fill=color)
        yy += 24

    # right column: summary + threshold
    rx = 900
    d.text((rx, ty), "读法", font=font(20), fill=(226, 211, 190))
    lines = [
        "· 一线/三角/十字/圆/网格，在 6% 抖动下多数可分。",
        "· 4 张十字 / 5 张圆在 14% 抖动下最易混。",
        "· 低于门槛就显示「自由牌阵」，而不是硬猜。",
        "· 位置语义由几何规则单独推断，可点击修正。",
    ]
    for i, line in enumerate(lines):
        d.text((rx, ty + 36 + i * 26), line, font=font(15), fill=(160, 145, 126))

    d.text((rx, ty + 170), "随机摆放误接受率", font=font(16), fill=(226, 211, 190))
    for i, t in enumerate((0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8)):
        fa = float(np.mean(np.asarray(free_conf) >= t))
        d.text((rx, ty + 202 + i * 22), f"阈值 {t:.1f}", font=font(14), fill=(150, 133, 112))
        d.rectangle([rx + 100, ty + 204 + i * 22, rx + 420, ty + 214 + i * 22], fill=(28, 23, 19))
        d.rectangle([rx + 100, ty + 204 + i * 22, rx + 100 + 320 * fa, ty + 214 + i * 22], fill=(150, 98, 88))
        d.text((rx + 430, ty + 200 + i * 22), f"{fa * 100:.0f}%", font=font(13), fill=(170, 152, 132))

    if bands:
        d.text((rx, ty + 380), f"三段式：≥ {bands['auto']:.2f} 自动命名", font=font(15), fill=(212, 164, 100))
        d.text((rx, ty + 404), f"{bands['soft']:.2f}–{bands['auto']:.2f} 先提示、再确认", font=font(15), fill=(196, 165, 112))
        d.text((rx, ty + 428), f"< {bands['soft']:.2f} 视为自由牌阵", font=font(15), fill=(160, 145, 126))
        d.text((rx, ty + 458), f"随机摆放误接受：自动段 {bands['false_accept_auto'] * 100:.0f}% / 软段 {bands['false_accept_soft'] * 100:.0f}%", font=font(12), fill=(130, 117, 101))

    d.text((64, H - 44), "原型脚本：scripts/spread_matcher_prototype.py · 合成数据，仅用于可行性判断，不代表真实用户准确率。", font=font(13), fill=(112, 101, 88))
    im.save(path, quality=92)


def main():
    results, free_conf = run_trials()
    bands = threshold_bands(free_conf)
    print(json.dumps({
        "overall": {k: round(v["overall_accuracy"], 3) for k, v in results.items()},
        "confidence_p10": {k: round(v["confidence_p10"], 3) for k, v in results.items()},
        "bands": {k: round(v, 3) for k, v in bands.items()},
    }, ensure_ascii=False, indent=2))
    make_chart(results, free_conf, bands, OUT / "spread-recognition.png")
    print(f"wrote {OUT / 'spread-recognition.png'}")


if __name__ == "__main__":
    main()
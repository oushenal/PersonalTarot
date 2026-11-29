/* Geometry-only spread recognition.
 *
 * The 25 layouts below follow tarotal.com/zh/tarot-spreads (面试求职 removed
 * by request). `layout` is the site's 0–100 diagram coordinate; `points` are
 * centred, scale-normalised versions used by the matcher. Detection is
 * translation + scale only: cards are never rotated for recognition.
 *
 * `shape` groups layouts that are geometrically indistinguishable or nearly
 * indistinguishable. The UI should offer those as candidates instead of
 * silently forcing one name.
 */

const raw = (layout) => layout.map(([x, y]) => [(x - 50) / 50, (y - 50) / 50]);

const layouts = {
  single: [[50, 50]],
  threeCard: [[25, 50], [50, 50], [75, 50]],
  triangle: [[50, 70], [30, 25], [70, 25]],
  fourElements: [[30, 60], [70, 25], [70, 60], [30, 25]],
  diamond: [[50, 82], [75, 50], [25, 50], [50, 18]],
  gypsyCross: [[50, 20], [50, 80], [20, 50], [80, 50], [50, 50]],
  twoChoices: [[50, 75], [35, 50], [65, 50], [20, 22], [80, 22]],
  pentacle: [[50, 15], [25, 40], [37, 75], [63, 75], [75, 40]],
  cross: [[50, 50], [20, 50], [80, 50], [50, 20], [50, 75]],
  pyramid: [[35, 85], [50, 85], [65, 85], [50, 55], [50, 25], [15, 70], [30, 40], [85, 70], [70, 40]],
  hexagram: [[50, 18], [75, 73], [25, 73], [50, 82], [25, 28], [75, 28], [50, 50]],
  chakra: [[50, 85], [50, 72], [50, 59], [50, 46], [50, 33], [50, 20], [50, 7]],
  horseshoe: [[22, 82], [22, 56], [30, 30], [50, 15], [70, 30], [78, 56], [78, 82]],
  celtic: [[30, 42], [35, 46], [30, 15], [30, 70], [50, 42], [10, 42], [75, 85], [75, 65], [75, 45], [75, 18]],
  coreIssue: [[50, 22], [28, 60], [50, 70], [72, 60]],
  yesNo: [[33, 50], [50, 50], [67, 50]],
  pastLife: [[55, 78], [72.5, 68], [90, 58], [33, 78], [33, 60], [33, 42], [18, 20], [33, 20], [48, 20]],
  guidingStar: [[50, 45], [25, 60], [25, 80], [75, 60], [75, 80], [50, 90], [50, 18]],
  selfDiscovery: [[50, 75], [30, 55], [50, 30], [70, 55]],
  relationship: [[50, 78], [50, 25], [30, 50], [50, 50], [80, 50], [60, 58]],
  financial: [[50, 75], [50, 52], [65, 45], [35, 45], [50, 30]],
  futureLover: [[15, 15], [27, 35], [37, 52], [50, 72], [63, 52], [73, 35], [85, 15]],
  inspiration: [[25, 30], [50, 30], [75, 30], [25, 70], [50, 70], [75, 70]],
  venus: [[20, 35], [80, 35], [50, 15], [50, 40], [50, 60], [50, 85], [20, 75], [80, 75]],
  opportunityCross: [[50, 50], [30, 30], [70, 30], [30, 70], [70, 70]],
};

const descriptions = {
  single: "最简单直接的牌阵，适合快速获得指引或每日占卜。",
  threeCard: "过去、现在、未来，提供问题的完整脉络与发展趋势。",
  triangle: "三张牌组成稳固三角形，对应身、心、灵三位一体。",
  fourElements: "火、水、风、土四大元素，全面分析问题的各个层面。",
  diamond: "四张牌组成钻石，聚焦核心、外在环境、内在心理与发展建议。",
  gypsyCross: "五张十字，探索关系的核心、精神、现实、过去与未来。",
  twoChoices: "两条路径的利弊与可能结果，帮助看清选择。",
  pentacle: "五张五芒星，对应灵性、智慧、物质、情感与行动。",
  cross: "中心、阻碍、助力、灵性指引与行动方向。",
  pyramid: "九张金字塔，从基础到顶端逐步揭示发展与结果。",
  hexagram: "七张六芒星，呈现内在与外在、过去与未来的完整面貌。",
  chakra: "七张对应七个脉轮，检视身心灵的平衡状态。",
  horseshoe: "七张马蹄，提供多层面的完整视角来分析问题。",
  celtic: "十张凯尔特十字，深入而全面的洞察，适合重要问题。",
  coreIssue: "四张直指核心：根本原因、当前状况、影响因素与解决方向。",
  yesNo: "三张是非牌，给出有利因素、不利因素与建议。",
  pastLife: "九张探索前世因缘与今生课题，揭示灵魂旅程。",
  guidingStar: "七张十字星，指引当前处境与未来发展路径。",
  selfDiscovery: "四张内在探索：真实自我、情感需求、潜在天赋与成长方向。",
  relationship: "六张解析双方感受、关系优势、挑战、氛围与改善建议。",
  financial: "五张分析财务状态、收入、支出、障碍与改善建议。",
  futureLover: "七张 V 字，探索未来恋人与感情发展。",
  inspiration: "六张两行三列，探索创意灵感与实践路径。",
  venus: "八张双十字，深入探索爱情各面向。",
  opportunityCross: "五张 X 字，探索当前机会与选择。",
};

const defs = [
  ["single", "单张牌", "single", [], "single"],
  ["threeCard", "三张牌阵", "line3", ["过去", "现在", "未来"], "threeCard"],
  ["triangle", "圣三角牌阵", "triangle3", ["身", "心", "灵"], "triangle"],
  ["fourElements", "四元素牌阵", "fourElements", ["火", "水", "风", "土"], "fourElements"],
  ["diamond", "钻石牌阵", "diamond4", ["问题的核心", "外在环境", "内在心理", "发展建议"], "diamond"],
  ["gypsyCross", "吉普赛十字法", "cross5", ["精神层面的连结", "物质层面的基础", "过去的影响", "未来的发展", "关系的核心"], "gypsyCross"],
  ["twoChoices", "二择一牌阵", "twoChoices", ["当前处境", "选择A的优势", "选择B的优势", "选择A的挑战", "选择B的挑战"], "twoChoices"],
  ["pentacle", "五芒星牌阵", "pentacle", ["灵性", "智慧", "物质", "情感", "行动"], "pentacle"],
  ["cross", "十字牌阵", "cross5", ["核心", "阻碍", "助力", "灵性指引", "行动方向"], "cross"],
  ["pyramid", "金字塔牌阵", "pyramid", ["根本基础", "核心动力", "外在环境", "发展挑战", "发展机会", "关键因素", "整合元素", "实现方式", "最终结果"], "pyramid"],
  ["hexagram", "六芒星牌阵", "hexagram", ["灵性指引", "未来可能", "外在行动", "物质基础", "内在情感", "过去影响", "核心本质"], "hexagram"],
  ["chakra", "七脉轮牌阵", "chakra", ["海底轮", "脐轮", "太阳神经丛", "心轮", "喉轮", "眉心轮", "顶轮"], "chakra"],
  ["horseshoe", "马蹄牌阵", "horseshoe", ["过去", "现在", "隐藏影响", "建议", "周遭态度", "阻碍", "结果"], "horseshoe"],
  ["celtic", "凯尔特十字", "celtic10", ["现况", "挑战", "意识", "潜意识", "过去", "近期未来", "内在", "外在", "希望与恐惧", "结果"], "celtic"],
  ["coreIssue", "直指核心牌阵", "coreIssue", ["根本原因", "当前状况", "影响因素", "解决方向"], "coreIssue"],
  ["yesNo", "是非牌阵", "line3", ["有利因素", "不利因素", "建议"], "yesNo"],
  ["pastLife", "前世今生牌阵", "pastLife", ["前世身份", "前世课题", "前世影响", "今生使命", "今生挑战", "今生天赋", "因果连结", "灵性成长", "终极指引"], "pastLife"],
  ["guidingStar", "指引之星", "guidingStar", ["中心", "左侧", "左下", "右侧", "右下", "下方", "上方"], "guidingStar"],
  ["selfDiscovery", "自我探索牌阵", "diamond4", ["真实自我", "情感需求", "潜在天赋", "成长方向"], "selfDiscovery"],
  ["relationship", "人际关系牌阵", "relationship", ["你的感受", "对方的感受", "关系优势", "关系挑战", "关系氛围", "改善建议"], "relationship"],
  ["financial", "财务牌阵", "financial", ["当前财务状态", "收入来源", "支出模式", "财务障碍", "改善建议"], "financial"],
  ["futureLover", "未来恋人牌阵", "futureLover", ["当前感情状态", "吸引关键", "未来恋人性格", "相遇时机", "潜在挑战", "顺利关键", "长远展望"], "futureLover"],
  ["inspiration", "灵感对应牌阵", "inspiration", ["当前创意能量", "灵感来源", "表达方向", "内在限制", "实践方法", "成果影响"], "inspiration"],
  ["venus", "爱神维纳斯牌阵", "venus", ["你的角色", "对方角色", "精神连结", "情感心灵", "沟通理解", "现实基础", "需要疗愈", "需要成长"], "venus"],
  ["opportunityCross", "X字机会牌阵", "opportunityCross", ["核心状况", "智慧机会", "行动机会", "情感机会", "物质机会"], "opportunityCross"],
];

export const SPREADS = defs.map(([id, name, shape, labels, key]) => ({
  id,
  name,
  shape,
  labels,
  points: raw(layouts[key]),
  layout: layouts[key],
  description: descriptions[id],
}));

const BY_COUNT = new Map();
for (const s of SPREADS) {
  if (!BY_COUNT.has(s.points.length)) BY_COUNT.set(s.points.length, []);
  BY_COUNT.get(s.points.length).push(s);
}

/** Centre and scale a point cloud. No rotation: board orientation is meaningful. */
function prep(points) {
  const n = points.length;
  const cx = points.reduce((a, p) => a + p[0], 0) / n;
  const cy = points.reduce((a, p) => a + p[1], 0) / n;
  let p = points.map(([x, y]) => [x - cx, y - cy]);
  const rms = Math.sqrt(p.reduce((a, [x, y]) => a + x * x + y * y, 0) / n) || 1;
  return p.map(([x, y]) => [x / rms, y / rms]);
}

function rmse(a, b) {
  if (a.length !== b.length) return Infinity;
  if (!a.length) return 0;
  return Math.sqrt(a.reduce((sum, [x, y], i) => sum + (x - b[i][0]) ** 2 + (y - b[i][1]) ** 2, 0) / a.length);
}

/* Cards are drawn in arbitrary order, so the same point set can arrive in any
 * permutation. Find the cheapest one-to-one assignment instead of trusting
 * array order. This is order-independent but not rotation-invariant.
 */
function assignCost(a, b) {
  const n = a.length;
  if (!n || n > 16) return Infinity;
  const full = 1 << n;
  const dp = new Float64Array(full).fill(Infinity);
  dp[0] = 0;
  for (let mask = 0; mask < full; mask++) {
    if (dp[mask] === Infinity) continue;
    const j = popcount(mask);
    if (j >= n) continue;
    for (let i = 0; i < n; i++) {
      if (mask & (1 << i)) continue;
      const d = (a[i][0] - b[j][0]) ** 2 + (a[i][1] - b[j][1]) ** 2;
      const nm = mask | (1 << i);
      if (dp[mask] + d < dp[nm]) dp[nm] = dp[mask] + d;
    }
  }
  return Math.sqrt(dp[full - 1] / n);
}

function popcount(v) {
  v = v - ((v >>> 1) & 0x55555555);
  v = (v & 0x33333333) + ((v >>> 2) & 0x33333333);
  return (((v + (v >>> 4)) & 0x0F0F0F0F) * 0x01010101) >>> 24;
}

const PREP = new Map(SPREADS.map((s) => [s.id, prep(s.points)]));

function area3(a, b, c) {
  return Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2;
}

/**
 * @param {Array<[number, number]>} points screen positions
 * @param {string|null} preferred id chosen from a previous candidate list
 */
export function classify(points, preferred = null) {
  const n = points.length;
  if (n === 0) return null;
  const candidates = BY_COUNT.get(n) || [];
  if (!candidates.length) {
    return { id: "free", name: "自由牌阵", confidence: 0, band: "free", labels: {}, candidates: [], shape: "free" };
  }
  if (n === 1) {
    const s = candidates[0];
    return { ...s, confidence: 1, band: "auto", labels: {}, candidates: [s] };
  }

  // Three cards are either a line or a triangle. A tiny, crowded triangle has
  // the same shape as a big one; only the area ratio matters, not its size.
  if (n === 3) {
    let maxD = 0;
    for (let i = 0; i < 3; i++) {
      for (let j = i + 1; j < 3; j++) {
        maxD = Math.max(maxD, Math.hypot(points[i][0] - points[j][0], points[i][1] - points[j][1]));
      }
    }
    const ratio = maxD > 0 ? area3(points[0], points[1], points[2]) / (maxD * maxD) : 0;
    if (ratio > 0.04) {
      const tri = candidates.find((s) => s.id === "triangle");
      if (tri) {
        return {
          ...tri,
          confidence: 0.9,
          band: "auto",
          labels: assignLabels(points, tri),
          candidates: [tri],
          shape: tri.shape,
          fit: 0,
          nextFit: null,
        };
      }
    }
  }

  const p = prep(points);
  const ranked = candidates
    .map((s) => ({ s, err: assignCost(p, PREP.get(s.id)) }))
    .sort((a, b) => a.err - b.err);
  const best = ranked[0];
  const nextShape = ranked.find((r) => r.s.shape !== best.s.shape);
  const group = ranked.filter((r) => r.s.shape === best.s.shape).map((r) => r.s);
  const chosen = (preferred && group.find((s) => s.id === preferred)) || best.s;
  const confidence = Math.max(0, Math.min(0.98, 1 - best.err / 0.35));
  const band = confidence >= 0.55 ? "auto" : confidence >= 0.35 ? "soft" : "free";
  const withLabels = group.map((s) => ({
    ...s,
    labels: band === "free" ? {} : assignLabels(points, s),
  }));
  return {
    ...chosen,
    confidence,
    band,
    labels: band === "free" ? {} : assignLabels(points, chosen),
    candidates: withLabels,
    shape: chosen.shape,
    // kept for debugging/telemetry only
    fit: best.err,
    nextFit: nextShape ? nextShape.err : null,
  };
}

/** Attach a semantic label to each card by fitting the template's point cloud. */
export function assignLabels(points, spread) {
  const n = points.length;
  const tpl = spread.points;
  const labels = {};

  if (n === 0) return labels;
  const p = prep(points);
  const t = prep(tpl);
  const pairs = [];
  points.forEach((_, i) => t.forEach((_, j) => {
    pairs.push({ i, j, d: Math.hypot(p[i][0] - t[j][0], p[i][1] - t[j][1]) });
  }));
  pairs.sort((a, b) => a.d - b.d);
  const usedI = new Set(), usedJ = new Set();
  for (const { i, j } of pairs) {
    if (usedI.has(i) || usedJ.has(j)) continue;
    usedI.add(i); usedJ.add(j);
    labels[i] = spread.labels[j];
  }
  return labels;
}

/** Small seeded RNG for reproducible draws. */
export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function cryptoSeed() {
  const arr = new Uint32Array(2);
  crypto.getRandomValues(arr);
  return arr[0] ^ arr[1];
}
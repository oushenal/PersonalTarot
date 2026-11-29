/* Geometry-only spread recognition. The templates are an internal vocabulary,
   not presets the reader has to choose from. */

export const SPREADS = [
  { id: "single", name: "单张牌", labels: ["此刻"], points: [[0, 0]] },
  { id: "pair", name: "两张牌", labels: ["此岸", "彼岸"], points: [[-1, 0], [1, 0]] },
  { id: "line3", name: "三张牌阵", labels: ["过去", "现在", "未来"], points: [[-1, 0], [0, 0], [1, 0]] },
  { id: "triangle3", name: "圣三角牌阵", labels: ["过去", "现在", "未来"], points: [[0, -0.8], [-0.95, 0.55], [0.95, 0.55]] },
  { id: "line4", name: "四张一线", labels: ["起", "承", "转", "合"], points: [[-1.5, 0], [-0.5, 0], [0.5, 0], [1.5, 0]] },
  { id: "grid4", name: "四元素牌阵", labels: ["现状", "阻力", "资源", "走向"], points: [[-0.8, -0.5], [0.8, -0.5], [-0.8, 0.5], [0.8, 0.5]] },
  { id: "cross4", name: "十字牌阵", labels: ["过去", "未来", "显", "隐"], points: [[-1, 0], [1, 0], [0, -1], [0, 1]] },
  { id: "line5", name: "五张一线", labels: ["起", "承", "转", "合", "余"], points: [[-2, 0], [-1, 0], [0, 0], [1, 0], [2, 0]] },
  { id: "cross5", name: "五张十字", labels: ["核心", "过去", "未来", "阻力", "建议"], points: [[0, 0], [-1, 0], [1, 0], [0, -1], [0, 1]] },
  { id: "circle5", name: "五张圆", labels: ["缘起", "显现", "转折", "沉淀", "回归"], points: Array.from({ length: 5 }, (_, i) => {
    const a = (-90 + i * 72) * Math.PI / 180;
    return [Math.cos(a), Math.sin(a)];
  }) },
  { id: "arc5", name: "五张弧", labels: ["起", "展", "折", "归", "余"], points: [-160, -120, -80, -40, 0].map((deg) => {
    const a = deg * Math.PI / 180;
    return [Math.cos(a), Math.sin(a)];
  }) },
  { id: "line6", name: "六张一线", labels: ["起", "承", "转", "合", "归", "余"], points: [[-2.5, 0], [-1.5, 0], [-0.5, 0], [0.5, 0], [1.5, 0], [2.5, 0]] },
  { id: "grid6", name: "六宫格", labels: ["因", "缘", "果", "内", "外", "行"], points: [[-1, -0.55], [0, -0.55], [1, -0.55], [-1, 0.55], [0, 0.55], [1, 0.55]] },
  { id: "circle6", name: "六张圆", labels: ["一", "二", "三", "四", "五", "六"], points: [-90, -30, 30, 90, 150, 210].map((deg) => {
    const a = deg * Math.PI / 180;
    return [Math.cos(a), Math.sin(a)];
  }) },
  { id: "arc7", name: "七张弧", labels: ["一", "二", "三", "四", "五", "六", "七"], points: [-170, -140, -110, -80, -50, -20, 10].map((deg) => {
    const a = deg * Math.PI / 180;
    return [Math.cos(a), Math.sin(a)];
  }) },
  { id: "celtic10", name: "凯尔特十字", labels: ["现状", "挑战", "根基", "过去", "目标", "近未来", "自我", "环境", "希望与恐惧", "结果"], points: [
    [0, 0], [0.07, 0.02], [-0.06, 0.15], [-0.25, 0], [0, -0.17],
    [0.24, 0], [0.48, 0.24], [0.48, 0.12], [0.48, 0], [0.48, -0.12],
  ] },
];

const BY_COUNT = new Map();
for (const s of SPREADS) {
  if (!BY_COUNT.has(s.points.length)) BY_COUNT.set(s.points.length, []);
  BY_COUNT.get(s.points.length).push(s);
}

function normalize(points) {
  const n = points.length;
  const cx = points.reduce((a, p) => a + p[0], 0) / n;
  const cy = points.reduce((a, p) => a + p[1], 0) / n;
  let p = points.map(([x, y]) => [x - cx, y - cy]);
  const rms = Math.sqrt(p.reduce((a, [x, y]) => a + x * x + y * y, 0) / n);
  if (rms < 1e-9) return p;
  p = p.map(([x, y]) => [x / rms, y / rms]);
  if (n >= 2) {
    let xx = 0, xy = 0, yy = 0;
    for (const [x, y] of p) { xx += x * x; xy += x * y; yy += y * y; }
    const angle = 0.5 * Math.atan2(2 * xy, xx - yy);
    const c = Math.cos(-angle), s = Math.sin(-angle);
    p = p.map(([x, y]) => [c * x - s * y, s * x + c * y]);
  }
  return p;
}

function signature(points) {
  const p = normalize(points);
  if (p.length < 2) return [];
  const d = [];
  for (let i = 0; i < p.length; i++) {
    for (let j = i + 1; j < p.length; j++) {
      d.push(Math.hypot(p[i][0] - p[j][0], p[i][1] - p[j][1]));
    }
  }
  return d.sort((a, b) => a - b);
}

function rmse(a, b) {
  if (a.length !== b.length) return Infinity;
  if (!a.length) return 0;
  return Math.sqrt(a.reduce((sum, v, i) => sum + (v - b[i]) ** 2, 0) / a.length);
}

export function classify(points) {
  const n = points.length;
  if (n === 0) return null;
  const candidates = BY_COUNT.get(n) || [];
  if (!candidates.length) return { id: "free", name: "自由牌阵", confidence: 0, band: "free", labels: {} };
  if (n === 1) return { ...candidates[0], confidence: 1, band: "auto", labels: { 0: candidates[0].labels[0] } };

  const sig = signature(points);
  const ranked = candidates.map((s) => ({ s, err: rmse(sig, signature(s.points)) })).sort((a, b) => a.err - b.err);
  const best = ranked[0];
  const second = ranked[1];
  let chosen = best.s;
  let confidence = second ? Math.max(0, Math.min(1, 1 - best.err / (second.err || 1e-9))) : 1;

  // Three points: distance alone cannot tell a line from a triangle after
  // rotation normalisation. Use the actual screen shape.
  if (n === 3) {
    const xs = points.map((p) => p[0]);
    const ys = points.map((p) => p[1]);
    const spanX = Math.max(...xs) - Math.min(...xs) || 1;
    const spanY = Math.max(...ys) - Math.min(...ys) || 1;
    let apex = 0, apexD = -1;
    for (let i = 0; i < 3; i++) {
      const a = points[(i + 1) % 3], b = points[(i + 2) % 3];
      const p = points[i];
      const dx = b[0] - a[0], dy = b[1] - a[1];
      const d = Math.abs(dy * p[0] - dx * p[1] + b[0] * a[1] - b[1] * a[0]) / Math.hypot(dx, dy);
      if (d > apexD) { apexD = d; apex = i; }
    }
    const vertical = spanY > spanX * 0.22;
    chosen = SPREADS.find((s) => s.id === (vertical && apexD > spanX * 0.18 ? "triangle3" : "line3"));
    confidence = 0.92;
  }

  // A four-point square and a four-point cross are the same point cloud rotated
  // by 45°. Use screen orientation, not distance alone, to choose the name.
  if (n === 4 && (chosen.id === "cross4" || chosen.id === "grid4")) {
    const xs = points.map((p) => p[0]);
    const ys = points.map((p) => p[1]);
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const spanX = maxX - minX || 1;
    const spanY = maxY - minY || 1;
    const cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
    const nearCenter = points.filter(([x, y]) =>
      Math.abs(x - cx) < spanX * 0.18 || Math.abs(y - cy) < spanY * 0.18
    ).length;
    chosen = SPREADS.find((s) => s.id === (nearCenter >= 3 ? "cross4" : "grid4"));
    confidence = 1;
  }

  return {
    ...chosen,
    confidence,
    band: confidence >= 0.55 ? "auto" : confidence >= 0.35 ? "soft" : "free",
    labels: confidence >= 0.35 ? assignLabels(points, chosen) : {},
  };
}

/** Attach a semantic label to each card by fitting the template's point cloud. */
export function assignLabels(points, spread) {
  const n = points.length;
  const tpl = spread.points;
  const labels = {};

  // An arc reads as a sequence on the table; sort its labels left-to-right.
  if (spread.id === "arc5" || spread.id === "arc7") {
    points.map((p, i) => ({ i, x: p[0] })).sort((a, b) => a.x - b.x)
      .forEach((v, k) => { labels[v.i] = spread.labels[k]; });
    return labels;
  }

  const cx = points.reduce((a, p) => a + p[0], 0) / n;
  const cy = points.reduce((a, p) => a + p[1], 0) / n;
  const tx = tpl.reduce((a, p) => a + p[0], 0) / n;
  const ty = tpl.reduce((a, p) => a + p[1], 0) / n;
  const pr = Math.sqrt(points.reduce((a, [x, y]) => a + (x - cx) ** 2 + (y - cy) ** 2, 0) / n) || 1;
  const tr = Math.sqrt(tpl.reduce((a, [x, y]) => a + (x - tx) ** 2 + (y - ty) ** 2, 0) / n) || 1;
  const scaled = tpl.map(([x, y]) => [cx + (x - tx) * pr / tr, cy + (y - ty) * pr / tr]);

  const pairs = [];
  points.forEach((p, i) => scaled.forEach((t, j) => {
    pairs.push({ i, j, d: Math.hypot(p[0] - t[0], p[1] - t[1]) });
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
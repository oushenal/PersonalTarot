/* 78-card text layer. RWS images are public domain; the reading copy is original,
   written in a plain, agency-first voice rather than fortune-telling absolutes. */

const MAJORS = [
  { n: 0, name: "愚人", en: "The Fool", kw: ["起点", "信任", "未知"],
    up: "一个尚未被定义的起点。你不需要先证明自己准备好了，但要看一眼脚下。",
    rev: "冲动或逃避被误认成自由；先把最小的风险说清楚。" },
  { n: 1, name: "魔术师", en: "The Magician", kw: ["意图", "工具", "行动"],
    up: "你手边其实已经有工具。关键是把意图、语言和行动对准同一件事。",
    rev: "技巧压过了诚意，或能量散在太多方向；先收回一件事。" },
  { n: 2, name: "女祭司", en: "The High Priestess", kw: ["直觉", "静默", "未显"],
    up: "答案还没浮出水面。安静下来，先听那些不合逻辑但持续的直觉。",
    rev: "沉默变成了隔绝，或你在用神秘感回避沟通。" },
  { n: 3, name: "皇后", en: "The Empress", kw: ["滋养", "丰盛", "身体"],
    up: "丰盛来自允许自己被滋养。照顾身体、关系和创造力的土壤。",
    rev: "过度付出或停在舒适区，让丰盛变成负担。" },
  { n: 4, name: "皇帝", en: "The Emperor", kw: ["边界", "秩序", "承担"],
    up: "需要边界、结构和可执行的秩序。承担起制定规则的那部分责任。",
    rev: "控制过紧，或权威缺席；先分清哪条规则真的必要。" },
  { n: 5, name: "教皇", en: "The Hierophant", kw: ["传统", "学习", "信念"],
    up: "传统、学习和共同信念提供框架。找到一个值得请教的过来人。",
    rev: "形式还在，意义已经空了；你可以选择自己的仪式。" },
  { n: 6, name: "恋人", en: "The Lovers", kw: ["选择", "对齐", "关系"],
    up: "这是一个关于选择与对齐的牌。你真正看重的东西，正在要求被放进决定里。",
    rev: "价值冲突没有说开，选择被拖延成消耗。" },
  { n: 7, name: "战车", en: "The Chariot", kw: ["意志", "方向", "推进"],
    up: "意志把相反的力量套在一起。方向明确时，速度才是优势。",
    rev: "硬冲或失控；先确认缰绳在谁手里。" },
  { n: 8, name: "力量", en: "Strength", kw: ["温柔", "勇气", "驯服"],
    up: "温柔不等于软弱。真正的力量是能和自己的冲动待在一起。",
    rev: "自我怀疑或压抑；别用忍耐代替边界。" },
  { n: 9, name: "隐者", en: "The Hermit", kw: ["独处", "照见", "节奏"],
    up: "需要一段主动的独处。把外界的声音调小，灯照脚下就够了。",
    rev: "独处变成逃避，或你太久没有和人校准。" },
  { n: 10, name: "命运之轮", en: "Wheel of Fortune", kw: ["周期", "转折", "趋势"],
    up: "周期正在转动，很多事不由单点控制。看清趋势，再决定站哪里。",
    rev: "重复的循环被看见；改变需要打断旧习惯。" },
  { n: 11, name: "正义", en: "Justice", kw: ["平衡", "因果", "诚实"],
    up: "事实、因果和边界需要被摆平。诚实地看自己签下的条款。",
    rev: "双标或回避责任；先承认对你有利的那部分。" },
  { n: 12, name: "倒吊人", en: "The Hanged Man", kw: ["暂停", "换位", "代价"],
    up: "暂停不是失败。换一个角度，代价和收获会同时变清楚。",
    rev: "无意义的等待，或把牺牲当成筹码。" },
  { n: 13, name: "死神", en: "Death", kw: ["结束", "清理", "过渡"],
    up: "一个阶段真的结束了。结束得干净，新的东西才有位置。",
    rev: "抗拒结束，或反复回到已知的痛里。" },
  { n: 14, name: "节制", en: "Temperance", kw: ["调配", "剂量", "耐心"],
    up: "把不同的东西调成可饮的温度。节奏、剂量和耐心是关键。",
    rev: "过度或失衡；先减掉一点，而不是再加。" },
  { n: 15, name: "恶魔", en: "The Devil", kw: ["欲望", "依赖", "看见"],
    up: "欲望、依赖或恐惧正在绑住你。看见绳结，才有松开的可能。",
    rev: "开始松开；但别把自由当成另一种放纵。" },
  { n: 16, name: "塔", en: "The Tower", kw: ["震动", "真相", "重建"],
    up: "旧结构被击穿，真相来得突然。先保住人，再谈重建。",
    rev: "震动被延迟，或你在修补一个不该继续的壳。" },
  { n: 17, name: "星星", en: "The Star", kw: ["希望", "修复", "方向"],
    up: "希望不是保证，是方向。把愿望拆成一个今晚能做的动作。",
    rev: "信心被耗尽；先允许自己失望，再找微光。" },
  { n: 18, name: "月亮", en: "The Moon", kw: ["雾", "情绪", "想象"],
    up: "情绪和想象把路照得忽明忽暗。别在雾里做永久决定。",
    rev: "雾开始散，或你终于愿意说出害怕。" },
  { n: 19, name: "太阳", en: "The Sun", kw: ["清晰", "活力", "被看见"],
    up: "清晰、活力和被看见。可以庆祝，但别把高光当成常态。",
    rev: "光被云挡住；喜悦需要更具体的出口。" },
  { n: 20, name: "审判", en: "Judgement", kw: ["召唤", "复盘", "回应"],
    up: "一个召唤在回响。过去的事需要被重新命名，然后你才能回应。",
    rev: "自我审判太响；区分反省和惩罚。" },
  { n: 21, name: "世界", en: "The World", kw: ["完成", "整合", "循环"],
    up: "一个循环完成。收尾、整合，然后允许自己进入下一轮。",
    rev: "还差一个收尾；别用“差不多”代替完成。" },
];

const SUITS = {
  wands: {
    name: "权杖", en: "Wands", domain: "行动、热情与意愿",
    light: "把热情落到下一步行动", shadow: "急躁、消耗或方向分散",
    kw: "行动",
  },
  cups: {
    name: "圣杯", en: "Cups", domain: "情感、关系与感受",
    light: "让感受被说清楚", shadow: "情绪淹没判断，或过度迁就",
    kw: "情感",
  },
  swords: {
    name: "宝剑", en: "Swords", domain: "思考、语言与真相",
    light: "把事实和假设分开", shadow: "想得太多，语言变成刀",
    kw: "思考",
  },
  pentacles: {
    name: "星币", en: "Pentacles", domain: "现实、资源与身体",
    light: "回到身体、时间和资源", shadow: "只盯着结果，忽略可持续性",
    kw: "现实",
  },
};

const RANKS = [
  null,
  { name: "一", en: "Ace", up: "一个开端正在出现", rev: "开头被延迟，或方向还没对准", kw: "开端" },
  { name: "二", en: "Two", up: "两种力量需要被放在一起看", rev: "对照变成了拉扯，先别急着二选一", kw: "对照" },
  { name: "三", en: "Three", up: "事情第一次成形", rev: "合作或表达卡在表面", kw: "成形" },
  { name: "四", en: "Four", up: "结构稳定下来，也可能开始停滞", rev: "稳定变成了僵持", kw: "结构" },
  { name: "五", en: "Five", up: "摩擦让人看见真正的缺口", rev: "冲突被回避，或损失感被放大", kw: "摩擦" },
  { name: "六", en: "Six", up: "流动恢复，关系或资源重新交换", rev: "修复还停留在姿态上", kw: "流动" },
  { name: "七", en: "Seven", up: "考验需要耐心和策略", rev: "坚持变成了硬撑", kw: "考验" },
  { name: "八", en: "Eight", up: "力量开始加速，熟练度提高", rev: "速度掩盖了细节", kw: "加速" },
  { name: "九", en: "Nine", up: "接近完成，但还差最后一步", rev: "临门一脚被焦虑拖住", kw: "将成" },
  { name: "十", en: "Ten", up: "一个周期走到尽头", rev: "旧结构已经过重", kw: "周期" },
  { name: "侍从", en: "Page", up: "新的消息或好奇心出现", rev: "消息零散，或只停在想象", kw: "消息" },
  { name: "骑士", en: "Knight", up: "一股明确的推力正在前进", rev: "冲得太快，方向未稳", kw: "推进" },
  { name: "王后", en: "Queen", up: "内在的成熟与照料", rev: "照顾别人之前先看自己", kw: "照料" },
  { name: "国王", en: "King", up: "外在的掌握与承担", rev: "控制欲压过了判断", kw: "掌握" },
];

const pad = (n) => String(n).padStart(2, "0");

export const CARDS = [
  ...MAJORS.map((c) => ({
    id: `major-${pad(c.n)}`,
    name: c.name,
    en: c.en,
    arcana: "major",
    suit: null,
    number: c.n,
    keywords: c.kw,
    upright: c.up,
    reversed: c.rev,
  })),
  ...Object.entries(SUITS).flatMap(([suit, s]) =>
    RANKS.slice(1).map((r, i) => {
      const n = i + 1;
      return {
        id: `${suit}-${pad(n)}`,
        name: `${s.name}${r.name}`,
        en: `${r.en} of ${s.en}`,
        arcana: "minor",
        suit,
        number: n,
        keywords: [r.kw, s.kw],
        upright: `${r.up}。在${s.domain}上，${s.light}。`,
        reversed: `${r.rev}。${s.shadow}。`,
      };
    })
  ),
];

export const CARD_BY_ID = new Map(CARDS.map((c) => [c.id, c]));

export const CRYSTALS = [
  { id: "clear", name: "白水晶", gloss: "放大能量", lens: "把此刻真正重要的东西放大来看，别让噪音替你做决定。", color: "#d9d2c4" },
  { id: "silver-obsidian", name: "银曜石", gloss: "照见暗处", lens: "先承认那个不愿被看见的部分；看见它，才有真正的选择。", color: "#8a8f96" },
  { id: "green-fluorite", name: "绿萤石", gloss: "整理思绪", lens: "把缠绕的念头分层放好，只留下今天能处理的一件。", color: "#7fa98e" },
  { id: "peridot", name: "橄榄石", gloss: "轻装前行", lens: "不必把所有责任都背在身上；先放下一个已经完成的任务。", color: "#9aa84f" },
  { id: "blue-calcite", name: "蓝方解石", gloss: "安静表达", lens: "把话说慢一点，先确认自己真正想表达的是什么。", color: "#6f8fb8" },
  { id: "obsidian", name: "黑曜石", gloss: "划清边界", lens: "边界不是拒绝，是把有限的精力留给真正重要的事。", color: "#2f2f33" },
  { id: "amethyst", name: "紫水晶", gloss: "平静心神", lens: "先让心神慢下来，再看问题；答案通常比焦虑慢半拍。", color: "#8f6fae" },
  { id: "garnet", name: "石榴石", gloss: "回到身体", lens: "先照顾睡眠、饮食和呼吸；身体稳了，判断才会稳。", color: "#8e3e39" },
  { id: "smoky-quartz", name: "烟晶", gloss: "落地成形", lens: "把想法落到一个具体动作上，哪怕很小，也算开始。", color: "#6d5a4c" },
  { id: "yellow-fluorite", name: "黄萤石", gloss: "清晰行动", lens: "只选一个方向先走三步；清晰会在行动里长出来。", color: "#c9a85a" },
];
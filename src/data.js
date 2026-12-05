/* 레일 크래프트 — 데이터 (지형·역·화물·스테이지) */
window.RC = window.RC || {};
(function (RC) {
  "use strict";

  RC.VERSION = "v2.0.0";
  RC.BASE = 32;                      // 아트 타일 원본 크기
  RC.W = 11; RC.H = 9;               // 모든 스테이지 공통 그리드

  RC.TERRAIN = {
    grass: { key: "grass", name: "풀", cost: 24, walk: true },
    forest: { key: "forest", name: "숲", cost: 44, walk: true },
    water: { key: "water", name: "강", cost: 96, walk: true },
    rock: { key: "rock", name: "바위", cost: 132, walk: true }
  };

  RC.CARGO = {
    wheat: { key: "wheat", name: "밀", color: "#e8b23c", dark: "#a97516" },
    coal: { key: "coal", name: "석탄", color: "#5b5b66", dark: "#33333c" },
    steel: { key: "steel", name: "강철", color: "#9aa8b8", dark: "#5f6b7a" },
    fish: { key: "fish", name: "생선", color: "#4fbfc8", dark: "#23818c" },
    people: { key: "people", name: "여행객", color: "#ee8f96", dark: "#b4525c" }
  };
  RC.CARGO_KEYS = ["wheat", "coal", "steel", "fish", "people"];

  RC.STATION = {
    farm: { key: "farm", name: "농장", makes: "wheat", needs: [], accent: "#e8b23c" },
    mine: { key: "mine", name: "탄광", makes: "coal", needs: [], accent: "#6d6d78" },
    iron: { key: "iron", name: "제철소", makes: "steel", needs: ["coal"], accent: "#c47a5a" },
    port: { key: "port", name: "항구", makes: "fish", needs: ["steel"], accent: "#4f8fd0" },
    town: { key: "town", name: "마을", makes: "people", needs: ["wheat", "fish"], accent: "#e08a6e" },
    city: { key: "city", name: "도시", makes: "people", needs: ["wheat", "fish", "people"], accent: "#b98ad8" }
  };
  RC.STATION_CHARS = { F: "farm", M: "mine", I: "iron", P: "port", T: "town", C: "city" };

  RC.BIOME_NAME = {
    plain: "푸른 평원", river: "쌍둥이 강", coal: "검은 탄광 골짜기", iron: "붉은 제철소 분지",
    port: "안개 항구", canyon: "협곡 스위치백", snow: "겨울 설산 터널", metro: "대륙 횡단 메트로폴리스"
  };

  // 11×9 지도. . 풀 / t 숲 / w 강 / r 바위, 역은 F M I P T C
  RC.STAGES = [
    {
      id: 0, biome: "plain", name: "푸른 평원", sub: "첫 선로 — 농장에서 마을로",
      budget: 320, time: 90, goal: 14, rate: 3.2, trainCost: 150, wagonCost: 140,
      tip: "화물이 쌓이면 선로를 늘려 더 많은 역을 이으세요",
      map: [
        "...........",
        "...........",
        "..F........",
        "...........",
        "....t......",
        "...........",
        "......T....",
        "...........",
        "..........."
      ],
      names: { "2,2": "해바라기 농장", "6,6": "아침 마을" }
    },
    {
      id: 1, biome: "river", name: "쌍둥이 강", sub: "다리를 놓아 두 강을 잇는다",
      budget: 560, time: 150, goal: 55, rate: 3.0, trainCost: 170, wagonCost: 150,
      tip: "강 위에는 다리가 놓입니다 — 값이 비쌉니다",
      map: [
        "...........",
        "..F..w..T..",
        ".....w.....",
        ".....w.....",
        "....ww.....",
        ".....w.....",
        "..P..w..C..",
        ".....w.....",
        "..........."
      ],
      names: { "2,1": "강가 농장", "8,1": "버드나무 마을", "2,6": "강가 항구", "8,6": "강 건너 도시" }
    },
    {
      id: 2, biome: "coal", name: "검은 탄광 골짜기", sub: "바위를 돌아 석탄을 내보낸다",
      budget: 600, time: 165, goal: 50, rate: 2.9, trainCost: 190, wagonCost: 160,
      tip: "바위는 터널로 뚫립니다 — 돌아가는 길이 싸다면 돌아가세요",
      map: [
        "...........",
        "..r.....r..",
        "..M.....I..",
        "..r.....r..",
        "...........",
        "..r.....r..",
        "..T.....P..",
        "..r.....r..",
        "..........."
      ],
      names: { "2,2": "검은갱 탄광", "8,2": "제철 골짜기", "2,6": "골짜기 마을", "8,6": "골짜기 항구" }
    },
    {
      id: 3, biome: "iron", name: "붉은 제철소 분지", sub: "석탄과 철이 강철이 된다",
      budget: 660, time: 180, goal: 60, rate: 2.8, trainCost: 210, wagonCost: 170,
      tip: "제철소는 석탄을 받고 강철을 냅니다",
      map: [
        "...........",
        "..M.....I..",
        "...........",
        "....rrr....",
        "...........",
        "..T..w..P..",
        ".....w.....",
        "..F.......t",
        "..........."
      ],
      names: { "2,1": "붉은 산 탄광", "8,1": "불꽃 제철소", "2,5": "분지 마을", "8,5": "강변 항구", "2,7": "분지 농장" }
    },
    {
      id: 4, biome: "port", name: "안개 항구", sub: "바다를 끼고 도는 화물선",
      budget: 720, time: 195, goal: 70, rate: 2.7, trainCost: 230, wagonCost: 180,
      tip: "항구는 강철을 받고 생선을 냅니다",
      map: [
        ".....ww....",
        "..P..ww.C..",
        ".....ww....",
        "..wwwwww...",
        ".....ww....",
        ".....ww.T..",
        "..F..ww....",
        ".....ww....",
        "..........."
      ],
      names: { "2,1": "안개 부두", "8,1": "등대 도시", "8,5": "어시장 마을", "2,6": "갯바람 농장" }
    },
    {
      id: 5, biome: "canyon", name: "협곡 스위치백", sub: "갈림길마다 방향을 골라야 한다",
      budget: 940, time: 215, goal: 80, rate: 2.5, trainCost: 250, wagonCost: 190,
      tip: "갈림길을 탭하면 열차가 탈 방향이 바뀝니다",
      map: [
        "...........",
        "..F.r.r.C..",
        "....r.r....",
        "..rrr.rrr..",
        "..T.....M..",
        "..rrr.rrr..",
        "....r.r....",
        "..P.r.r.I..",
        "..........."
      ],
      names: { "2,1": "절벽 농장", "8,1": "협곡 도시", "2,4": "스위치 마을", "8,4": "협곡 탄광", "2,7": "절벽 항구", "8,7": "협곡 제철소" }
    },
    {
      id: 6, biome: "snow", name: "겨울 설산 터널", sub: "눈보라 속 산을 뚫는다",
      budget: 1080, time: 235, goal: 90, rate: 2.4, trainCost: 270, wagonCost: 200,
      tip: "설산 바위는 터널 값이 비쌉니다 — 눈길을 찾으세요",
      map: [
        "...........",
        "..F..r..C..",
        "..rr.r.rr..",
        "..r.....r..",
        "..T..r..M..",
        "..r.....r..",
        "..rr.r.rr..",
        "..P..r..I..",
        "..........."
      ],
      names: { "2,1": "설원 농장", "8,1": "설산 도시", "2,4": "성에 마을", "8,4": "얼음 탄광", "2,7": "결빙 항구", "8,7": "설산 제철소" }
    },
    {
      id: 7, biome: "metro", name: "대륙 횡단 메트로폴리스", sub: "여덟 역, 하나의 대륙",
      budget: 1220, time: 260, goal: 105, rate: 2.6, trainCost: 290, wagonCost: 210,
      tip: "역이 많을수록 갈림길이 중요합니다",
      map: [
        "...........",
        ".F..M..I..P",
        "...........",
        "....r.r....",
        "...........",
        ".T..C..F..C",
        "...........",
        "...........",
        "..........."
      ],
      names: { "1,1": "북쪽 농장", "4,1": "중앙 탄광", "7,1": "중앙 제철소", "10,1": "동쪽 항구",
               "1,5": "서쪽 도시", "4,5": "남쪽 마을", "7,5": "남쪽 농장", "10,5": "남쪽 도시" }
    }
  ];

  // 무한 배차 — 역이 차례로 생기는 넓은 평원
  RC.ENDLESS = {
    id: "endless", biome: "plain", name: "무한 배차", sub: "끝없이 늘어나는 역과 화물",
    budget: 700, time: 300, goal: 0, rate: 3.0, trainCost: 180, wagonCost: 160,
    // 무한 배차 전용 규칙 — 화면·소개 카드·게임이 이 표 하나를 같이 읽습니다
    lostLimit: 14, spawnEvery: 28, capEvery: 52, capMax: 18, capStep: 1, trainGrowth: 1.35, rateFloor: 0.92, relaxAt: 180, relaxGap: 8,
    map: [
      "...........",
      "...........",
      "...........",
      "...........",
      "...........",
      "...........",
      "...........",
      "...........",
      "..........."
    ],
    spawn: [
      [5, 4, "mine"], [8, 1, "city"], [2, 6, "port"], [5, 7, "iron"],
      [9, 3, "town"], [1, 0, "city"], [6, 0, "farm"], [3, 8, "mine"],
      [10, 5, "port"], [4, 3, "farm"]
    ],
    start: [[2, 2, "farm"], [8, 6, "town"]]
  };

  RC.DAILY_MODS = [
    { key: "bounty", name: "풍요", desc: "화물 생산 +30%", rate: 0.77 },
    { key: "weather", name: "궂은 날씨", desc: "기차 속도 -15%", speed: 0.85 },
    { key: "thrifty", name: "검소", desc: "시작 예산 -120", budget: -120 },
    { key: "crowded", name: "붐비는 날", desc: "역 대기 한도 4칸", cap: 4 },
    { key: "longhaul", name: "긴 노선", desc: "화물 값 +30%", pay: 1.3 },
    { key: "rush", name: "잦은 적체", desc: "화물 생산 +45% · 한도 5칸", rate: 0.69, cap: 5 }
  ];

  // 열차 개조 — 급행 기관차 / 적재 칸 +1 (열차마다 따로)
  RC.EXPRESS_MUL = 1.45;
  RC.TRAIN_COLORS = ["#d94f43", "#3f7fd0", "#4f9f4a", "#c98a2e", "#8a5cc0", "#2f9e9e", "#b4525c", "#6f6a9a"];
  RC.expressCost = function (def) {
    return Math.round(((def && def.trainCost) || 150) * 1.25 / 10) * 10;
  };
  RC.trainWagonCost = function (def, n) {
    return Math.round((((def && def.wagonCost) || 140) * (0.85 + n * 0.55)) / 10) * 10;
  };

  // 특급(마스터) — 예산 적음 · 화물 빨리 쌓임 · 목표 상향
  RC.masterDef = function (def) {
    const d = Object.assign({}, def);
    d.master = true;
    d.budget = Math.round(def.budget * 0.85 / 10) * 10;
    d.time = Math.round(def.time * 0.88);
    d.goal = def.goal ? Math.round(def.goal * 1.15) : 0;
    d.rate = Math.round(def.rate * 0.9 * 100) / 100;
    d.trainCost = Math.round(def.trainCost * 1.1 / 10) * 10;
    d.wagonCost = Math.round(def.wagonCost * 1.1 / 10) * 10;
    d.tip = "특급 — " + (def.tip || "선로와 예산을 아껴 쓰세요");    return d;
  };

  // 철도 도감 — 화물 사슬·역·지형·특수 기믹
  RC.CODEX = {
    cargo: [
      { kind: "wheat", from: "농장", to: "마을", note: "가장 가까운 사슬. 마을이 밀을 받습니다." },
      { kind: "coal", from: "탄광", to: "제철소", note: "강철의 원료. 제철소가 없으면 쌓이기만 합니다." },
      { kind: "steel", from: "제철소", to: "항구", note: "석탄 → 강철. 항구가 강철을 받습니다." },
      { kind: "fish", from: "항구", to: "마을 · 도시", note: "강철 → 생선. 마을과 도시가 함께 받습니다." },
      { kind: "people", from: "마을 · 도시", to: "도시", note: "여행객은 도시로만 갑니다. 값이 가장 셉니다." }
    ],
    stations: [
      { type: "farm", role: "생산", line: "밀을 냅니다", note: "가장 먼저 세울 생산역. 마을과 이으세요." },
      { type: "mine", role: "생산", line: "석탄을 냅니다", note: "제철소와 이어야 석탄이 강철이 됩니다." },
      { type: "iron", role: "가공", line: "석탄 → 강철", note: "연기가 짙어지면 가공 중. 석탄이 끊기면 멈춥니다." },
      { type: "port", role: "가공", line: "강철 → 생선", note: "강철을 받아 생선을 냅니다. 마을·도시로 보내세요." },
      { type: "town", role: "소비", line: "밀 · 생선 수요", note: "여행객을 조금 냅니다. 도시로 보냅니다." },
      { type: "city", role: "소비", line: "밀 · 생선 · 여행객", note: "가장 많이 받습니다. 여행객 값이 가장 큽니다." }
    ],
    terrain: [
      { key: "grass", note: "기본 선로 값." },
      { key: "forest", note: "나무를 베고 놓습니다. 조금 비쌉니다." },
      { key: "water", note: "다리가 놓입니다. 비싸지만 강을 가르면 크게 돌아가지 않습니다." },
      { key: "rock", note: "터널. 가장 비쌉니다. 돌아가는 길과 값을 견주세요." }
    ],
    gimmick: [
      { name: "분기", desc: "선로가 세 갈래 이상 모이는 곳은 탭해 열차가 탈 방향을 정합니다." },
      { name: "대기 한도", desc: "역마다 화물이 쌓이는 한도. 가득 차면 6초마다 하나를 잃습니다 (무한 배차 3분 뒤에는 8초)." },
      { name: "연속 배달", desc: "4.2초 안에 다시 배달하면 ×1.12씩 오릅니다 (최대 ×2)." },
      { name: "급행 기관차", desc: "열차를 골라 개조하면 속도 +45% · 황금 트림 · 짙은 연기." },
      { name: "특송", desc: "4지역부터 주기적으로 뜹니다. 제한 시간 안에 아이콘 화물을 그 역으로." },
      { name: "특급 난이도", desc: "지역 카드에서 특급을 켜면 예산↓ · 화물↑ · 목표↑. 별은 따로 쌓입니다." }
    ]
  };

  // 업적 — 누적 기록과 한 판 기록
  RC.ACH = [
    { id: "first", name: "첫 배달", desc: "화물을 처음 나르기", goal: 1, of: "firstPay" },
    { id: "hundred", name: "백 번의 배달", desc: "누적 화물 100개", goal: 100, of: "delivered" },
    { id: "star3", name: "완벽한 배차", desc: "한 지역에서 별 3개", goal: 1, of: "perfect" },
    { id: "star9", name: "노선의 달인", desc: "별 9개 모으기", goal: 9, of: "stars" },
    { id: "combo10", name: "연속 10", desc: "한 판에서 10연속 배달", goal: 10, of: "comboMax" },
    { id: "clean", name: "무결점 완주", desc: "적체 0으로 지역 완주", goal: 1, of: "clean" },
    { id: "fleet", name: "차량기지", desc: "기차 5대 보유", goal: 5, of: "trainsMax" },
    { id: "warehouse", name: "큰 창고", desc: "역 한도 10칸", goal: 10, of: "capMax" },
    { id: "endless50", name: "무한 배차 50", desc: "무한 배차에서 50개 운송", goal: 50, of: "endless" },
    { id: "daily", name: "오늘의 기관사", desc: "오늘의 노선 완주", goal: 1, of: "daily" },
    { id: "wagon3", name: "만재 화차", desc: "화차 3칸까지 확장", goal: 3, of: "wagons" },
    { id: "all8", name: "대륙 횡단", desc: "8지역 모두 완주", goal: 8, of: "clears" },
    { id: "express", name: "급행 기관차", desc: "열차를 급행으로 개조", goal: 1, of: "express" },
    { id: "rush1", name: "첫 특송", desc: "특송 요청을 완수", goal: 1, of: "rush" },
    { id: "rush10", name: "특송반장", desc: "특송 10회 완수", goal: 10, of: "rush" },
    { id: "master1", name: "특급 기관사", desc: "특급 난이도로 지역 완주", goal: 1, of: "masterClears" },
    { id: "master8", name: "특급 대륙 횡단", desc: "특급 8지역 완주", goal: 8, of: "masterClears" },
    { id: "codex", name: "철도 박사", desc: "철도 도감 열람", goal: 1, of: "codex" },
    { id: "star24", name: "모든 별", desc: "별 24개 모으기", goal: 24, of: "stars" },
    { id: "gold10k", name: "만 골드", desc: "누적 10,000 G 벌기", goal: 10000, of: "goldTotal" }
  ];

  RC.PAY_BASE = 24;
  RC.PAY_PER_TILE = 1.6;
  RC.CAP = 6;
  RC.TRAIN_SPEED = 2.9;      // 타일/초
  RC.EXPRESS_SPEED = 4.4;

  RC.rngFor = function (seed) {
    let s = (seed >>> 0) || 1;
    return function () {
      s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0;
      return s / 4294967296;
    };
  };

  RC.dayKey = function (d) {
    d = d || new Date();
    const p = (n) => (n < 10 ? "0" + n : "" + n);
    return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate());
  };

  RC.dailyMods = function (dayKey) {
    let h = 2166136261;
    for (let i = 0; i < dayKey.length; i++) { h ^= dayKey.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
    const rnd = RC.rngFor(h);
    const pool = RC.DAILY_MODS.slice();
    const out = [];
    while (out.length < 3 && pool.length) {
      out.push(pool.splice(Math.floor(rnd() * pool.length), 1)[0]);
    }
    return out;
  };

  RC.dailyStage = function (dayKey) {
    const mods = RC.dailyMods(dayKey);
    let budget = 700, time = 190, rate = 3.0, goal = 18, cap = RC.CAP, speed = 1, pay = 1;
    mods.forEach((m) => {
      if (m.budget) budget += m.budget;
      if (m.rate) rate *= m.rate;
      if (m.cap) cap = m.cap;
      if (m.speed) speed *= m.speed;
      if (m.pay) pay *= m.pay;
    });
    // 날짜마다 다른 지도 — 캠페인 지도 중 하나를 골라 역만 그대로 사용
    let h = 5381;
    for (let i = 0; i < dayKey.length; i++) h = ((h * 33) ^ dayKey.charCodeAt(i)) >>> 0;
    const pick = h % 6 + 1; // 1..6 (강·탄광·제철·항구·협곡·설산)
    const base = RC.STAGES[pick];
    return {
      id: "daily", biome: base.biome, name: "오늘의 노선", sub: dayKey + " · 3분 스프린트",
      budget, time, goal, rate, trainCost: 190, wagonCost: 160, cap, speedMul: speed, payMul: pay,
      map: base.map, names: base.names, mods, dayKey,
      tip: "오늘의 조건 — " + mods.map((m) => m.name).join(" · ")
    };
  };

  // 지도 문자열 → 타일/역
  RC.parseMap = function (def, opts) {
    opts = opts || {};
    const tiles = [], stations = [];
    const W = RC.W, H = RC.H;
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const ch = (def.map[y] || "").charAt(x) || ".";
        let terr = "grass";
        if (ch === "t") terr = "forest"; else if (ch === "w") terr = "water";
        else if (ch === "r") terr = "rock";
        const st = RC.STATION_CHARS[ch];
        tiles.push({ x, y, terr, dirs: 0, pref: null, st: null, v: (x * 7 + y * 13) % 3 });
        if (st) {
          const s = {
            id: stations.length, type: st, x, y, tile: tiles.length - 1,
            name: (def.names && def.names[x + "," + y]) || RC.STATION[st].name + " " + (stations.length + 1),
            out: [], cap: opts.cap || RC.CAP, t: 0, bounce: 0, glow: 0, lost: 0, inbound: {}
          };
          tiles[tiles.length - 1].st = s.id;
          stations.push(s);
        }
      }
    }
    return { tiles, stations };
  };

  RC.ADJ = [
    [0, -1, 1], [1, -1, 2], [1, 0, 4], [1, 1, 8],
    [0, 1, 16], [-1, 1, 32], [-1, 0, 64], [-1, -1, 128]
  ];
  RC.OPP = { 1: 16, 2: 32, 4: 64, 8: 128, 16: 1, 32: 2, 64: 4, 128: 8 };
  RC.dirVec = function (bit) {
    for (let i = 0; i < 8; i++) if (RC.ADJ[i][2] === bit) return [RC.ADJ[i][0], RC.ADJ[i][1]];
    return [0, 0];
  };
  // L자 + 대각선 — 꺾임을 최소로 하는 타일 경로 (드래그 선로)
  RC.pathL = function (x0, y0, x1, y1) {
    const out = [];
    let x = x0, y = y0;
    const dx = Math.sign(x1 - x0), dy = Math.sign(y1 - y0);
    const ax = Math.abs(x1 - x0), ay = Math.abs(y1 - y0);
    if (ax >= ay) {
      while (Math.abs(x1 - x) > ay) { x += dx; out.push({ x, y }); }
    } else {
      while (Math.abs(y1 - y) > ax) { y += dy; out.push({ x, y }); }
    }
    while (x !== x1 || y !== y1) { x += dx; y += dy; out.push({ x, y }); }
    return out;
  };

  RC.bitBetween = function (ax, ay, bx, by) {
    const dx = bx - ax, dy = by - ay;
    for (let i = 0; i < 8; i++) if (RC.ADJ[i][0] === dx && RC.ADJ[i][1] === dy) return RC.ADJ[i][2];
    return 0;
  };
})(window.RC);

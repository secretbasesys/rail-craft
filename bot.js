// 밸런스 봇 — A*로 값싼 선로를 깔고 기차·화차를 사며 스테이지를 완주합니다.
// (실제 입력 경로와 같은 game.js의 startDrag/extendDrag/endDrag를 호출합니다)
window.RC.bot = function (opts) {
  const G = RC.G, S = G.S;
  const C = RC.TERRAIN;
  opts = opts || {};
  const W = RC.W, H = RC.H;

  function costOf(i) {
    const t = S.tiles[i];
    if (t.st != null) return 0;
    if (t.dirs) return 0;
    return C[t.terr].cost;
  }

  function astar(a, b) {
    const start = a.tile, goal = b.tile;
    const open = [{ i: start, f: 0 }];
    const g = new Float32Array(W * H).fill(1e9);
    const prev = new Int16Array(W * H).fill(-1);
    g[start] = 0;
    const hcost = (i) => {
      const x1 = S.tiles[i].x, y1 = S.tiles[i].y;
      return (Math.abs(x1 - b.x) + Math.abs(y1 - b.y)) * 8;
    };
    while (open.length) {
      open.sort((p, q) => p.f - q.f);
      const cur = open.shift().i;
      if (cur === goal) break;
      const nb = G.neighbors(cur);
      // 이웃이 없으면(빈 타일) 8방향 확장
      const list = nb.length ? nb : [];
      if (!list.length || cur === start) {
        for (let k = 0; k < 8; k++) {
          const nx = S.tiles[cur].x + RC.ADJ[k][0], ny = S.tiles[cur].y + RC.ADJ[k][1];
          if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
          list.push(ny * W + nx);
        }
      }
      for (const n of list) {
        const c = g[cur] + costOf(n) + (S.tiles[n].dirs ? 0 : 1);
        if (c < g[n]) { g[n] = c; prev[n] = cur; open.push({ i: n, f: c + hcost(n) }); }
      }
    }
    if (prev[goal] === -1) return null;
    const path = [goal];
    let c = goal;
    while (c !== start) { c = prev[c]; path.push(c); if (c < 0) return null; }
    const raw = path.reverse().map((i) => ({ x: S.tiles[i].x, y: S.tiles[i].y }));
    // 꺾임 최소화 — 긴 직선 + 대각선으로 다듬습니다
    const out = [raw[0]];
    let i = 0;
    while (i < raw.length - 1) {
      let j = raw.length - 1;
      for (; j > i + 1; j--) {
        const seg = RC.pathL(raw[i].x, raw[i].y, raw[j].x, raw[j].y);
        let ok = true;
        for (const p of seg) {
          const t = S.tiles[p.y * W + p.x];
          if (!t) { ok = false; break; }
          if (t.st != null && !(p.x === raw[j].x && p.y === raw[j].y)) { ok = false; break; }
        }
        if (ok) break;
      }
      const seg = RC.pathL(raw[i].x, raw[i].y, raw[j].x, raw[j].y);
      seg.forEach((p) => out.push(p));
      i = j;
    }
    return out;
  }

  function build(path) {
    if (!path) return false;
    G.startDrag(path[0].y * W + path[0].x);
    if (!S.drag) return false;
    for (let i = 1; i < path.length; i++) G.extendDrag(path[i].y * W + path[i].x);
    const ok = S.drag.valid;
    const built = G.endDrag();
    return built && ok;
  }

  function needsConnect(a, b) { return !G.connectedStations(a.id, b.id); }

  function pairs() {
    const out = [];
    S.stations.forEach((p) => {
      const mk = RC.STATION[p.type].makes;
      S.stations.forEach((c) => {
        if (c === p) return;
        if (RC.STATION[c.type].needs.indexOf(mk) >= 0) out.push([p, c]);
      });
    });
    return out;
  }

  // 역 연결 — 싼 순서로
  let builtCount = 0;
  function connectSome(maxBuild) {
    let built = 0;
    let guard = 0;
    while (built < maxBuild && guard++ < 12) {
      let best = null;
      pairs().forEach(([p, c]) => {
        if (!needsConnect(p, c)) return;
        const path = astar(p, c);
        if (!path) return;
        let cost = 0;
        for (let i = 1; i < path.length; i++) cost += costOf(path[i].y * W + path[i].x);
        if (cost > S.money - 6) return;
        if (!best || cost < best.cost) best = { p, c, path, cost };
      });
      if (!best) break;
      if (!build(best.path)) break;
      built++; builtCount++;
    }
    return built;
  }

  function agents() {
    const endless = S.mode === "endless";
    const tmax = endless ? 14 : 6;
    // 기차·화차 구매
    let guard = 0;
    while (guard++ < 6) {
      const trains = S.trains.length;
      if (trains < 2 && S.money > S.trainCost + 40) { G.buyTrain(); continue; }
      if (S.wagonLv < 2 && S.money > S.wagonCost + 80 && S.delivered > 5) { G.buyWagon(); continue; }
      if (trains < tmax && S.money > S.trainCost + 60) { G.buyTrain(); continue; }
      if (S.wagonLv < 3 && S.money > S.wagonCost + 180) { G.buyWagon(); continue; }
      break;
    }
    // 개조 — 여유가 있으면 급행·적재·대기 한도 (v1.6~v1.8 시스템을 실제로 씁니다)
    let g2 = 0;
    while (g2++ < (endless ? 8 : 3)) {
      const ex = RC.expressCost(S.def);
      const idle = S.trains.length >= 5 ? S.trains.find((t) => !t.express) : null;
      if (idle && S.money > ex + 400) { G.upgradeExpress(idle.id); continue; }
      const wtr = S.trains.length >= 4 ? S.trains.find((t) => (t.extraCap || 0) < 2) : null;
      const wc = RC.trainWagonCost(S.def, wtr ? wtr.extraCap : 0);
      if (wtr && S.money > wc + 400) { G.upgradeTrainWagon(wtr.id); continue; }
      const full = S.stations.filter((s) => s.out.length >= (endless ? 3 : s.cap - 1)).sort((a, b) => b.out.length - a.out.length)[0];
      if (full && S.money > G.capCost(full) + (endless ? 120 : 320)) { G.upgradeStation(full.id); continue; }
      break;
    }
  }

  connectSome(opts.maxBuild || 2);
  S.speed = 1;
  let lastBuild = 0;
  for (let step = 0; step < (opts.steps || 6000); step++) {
    G.update(0.05);
    if (step % 20 === 0) agents();
    if (step - lastBuild > (S.mode === "endless" ? 100 : 160)) { lastBuild = step; connectSome(1); }
    if (S.status !== "play") break;
  }
  return RC.G.summary();
};

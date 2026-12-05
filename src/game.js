/* 레일 크래프트 — 게임 로직 (선로 그래프·기차 배차·화물·경제) */
window.RC = window.RC || {};
(function (RC) {
  "use strict";
  const W = RC.W, H = RC.H;

  const S = {
    def: null, mode: "campaign", stageIndex: 0, seed: 1,
    tiles: [], stations: [], trains: [], money: 0,
    delivered: 0, lost: 0, time: 0, limit: 0,
    status: "play", paused: false, speed: 1, tool: "build",
    combo: 0, comboT: 0, comboMul: 1, best: 0,
    drag: null, hoverTile: -1, selectedStation: -1, selectedTrain: -1,
    stats: { rails: 0, trains: 0, wagons: 0, earned: 0, spent: 0, deliveries: 0 },
    wagonLv: 0, trainCost: 150, wagonCost: 140, capacity: 2,
    rateMul: 1, payMul: 1, speedMul: 1, cap: 6,
    spawnT: 0, spawnIdx: 0, events: [], toastQ: [],
    intro: 0, elapsed: 0, shake: 0, tutorial: false,
    startMoney: 0, dayKey: "", mods: [],
    master: false, rush: null, rushT: 0, rushDone: 0, trainSeq: 0, lastRush: null
  };

  let seedRnd = Math.random;
  let toastFn = function () {};
  let sfx = function () {};

  function idx(x, y) { return y * W + x; }
  function inb(x, y) { return x >= 0 && y >= 0 && x < W && y < H; }
  function stationAt(i) { const t = S.tiles[i]; return t && t.st != null ? S.stations[t.st] : null; }

  function neighbors(i) {
    const t = S.tiles[i], out = [];
    for (let k = 0; k < 8; k++) {
      const bit = RC.ADJ[k][2];
      if (!(t.dirs & bit)) continue;
      const nx = t.x + RC.ADJ[k][0], ny = t.y + RC.ADJ[k][1];
      if (inb(nx, ny)) out.push(idx(nx, ny));
    }
    return out;
  }

  function bfs(from, to) {
    if (from === to) return [from];
    const prev = new Int16Array(W * H).fill(-1);
    const q = [from]; prev[from] = from;
    for (let h = 0; h < q.length; h++) {
      const cur = q[h];
      const nb = neighbors(cur);
      for (let k = 0; k < nb.length; k++) {
        const n = nb[k];
        if (prev[n] !== -1) continue;
        prev[n] = cur;
        if (n === to) {
          const path = [n];
          let c = n;
          while (c !== from) { c = prev[c]; path.push(c); }
          return path.reverse();
        }
        q.push(n);
      }
    }
    return null;
  }

  function distMap(from) {
    const d = new Int16Array(W * H).fill(-1);
    const q = [from]; d[from] = 0;
    for (let h = 0; h < q.length; h++) {
      const cur = q[h], nb = neighbors(cur);
      for (let k = 0; k < nb.length; k++) {
        const n = nb[k];
        if (d[n] !== -1) continue;
        d[n] = d[cur] + 1; q.push(n);
      }
    }
    return d;
  }

  function connectedStations(a, b) {
    return !!bfs(S.stations[a].tile, S.stations[b].tile);
  }

  function init(def, opts) {
    opts = opts || {};
    S.def = def; S.mode = opts.mode || "campaign"; S.stageIndex = opts.stageIndex || 0;
    S.seed = opts.seed || 1; seedRnd = RC.rngFor(S.seed);
    const parsed = RC.parseMap(def, { cap: def.cap || RC.CAP });
    S.tiles = parsed.tiles; S.stations = parsed.stations;
    S.trains = [];
    S.money = def.budget; S.startMoney = def.budget;
    S.time = 0; S.limit = def.time;
    S.delivered = 0; S.lost = 0; S.status = "play"; S.paused = false; S.speed = 1;
    S.combo = 0; S.comboT = 0; S.comboMul = 1;
    S.wagonLv = 0; S.capacity = 2; S.trainCost = def.trainCost || 150; S.wagonCost = def.wagonCost || 140;
    S.rateMul = opts.rateMul || 1; S.payMul = opts.payMul || (def.payMul || 1); S.speedMul = opts.speedMul || (def.speedMul || 1);
    S.cap = def.cap || RC.CAP;
    S.stations.forEach((s) => { s.cap = S.cap; s.out = []; s.t = 1.2 + seedRnd() * 1.5; s.inbound = {}; });
    S.stats = { rails: 0, trains: 0, wagons: 0, earned: 0, spent: 0, deliveries: 0 };
    S.spawnT = 0; S.spawnIdx = 0; S.elapsed = 0; S.drag = null; S.selectedStation = -1; S.selectedTrain = -1;
    S.dayKey = def.dayKey || ""; S.mods = def.mods || [];
    S.master = !!def.master;
    S.lostLimit = def.lostLimit || (S.mode === "endless" ? RC.ENDLESS.lostLimit : (S.master ? Math.round(9 + 1.8 * S.stations.length) : 10 + 2 * S.stations.length));
    S.rush = null; S.rushDone = 0; S.lastRush = null; S.trainSeq = 0;
    S.rushT = S.master ? 26 : 34;
    S.intro = 3.2; S.tutorial = opts.tutorial || false;

    if (def.start) {
      def.start.forEach(([x, y, type]) => addStation(x, y, type));
    }
    // 첫 기차 — 첫 역에 무료 배치
    const first = S.stations[0];
    if (first) {
      const tr = makeTrain(first.tile);
      S.trains.push(tr);
    }
    return S;
  }

  function makeTrain(tileIdx) {
    const t = S.tiles[tileIdx];
    S.trainSeq = (S.trainSeq || 0) + 1;
    return {
      id: "t" + Math.floor(Math.random() * 1e6), num: S.trainSeq, x: t.x + 0.5, y: t.y + 0.5, tx: t.x, ty: t.y,
      state: "idle", wait: 0.5, path: [], node: 0, prog: 0, dir: [1, 0], facing: "e",
      cargo: [], target: -1, hold: false, alert: 0, smokeT: 0, chuffT: 0, loadT: 0, distance: 0,
      express: false, extraCap: 0
    };
  }

  function trainCap(tr) { return S.capacity + (tr.extraCap || 0); }

  function addStation(x, y, type) {
    const i = idx(x, y);
    if (S.tiles[i].st != null) return null;
    const s = {
      id: S.stations.length, type, x, y, tile: i,
      name: (S.def.names && S.def.names[x + "," + y]) || RC.STATION[type].name + " " + (S.stations.length + 1),
      out: [], cap: S.cap, t: 2.0, bounce: 0, glow: 0, lost: 0, inbound: {}
    };
    S.tiles[i].st = s.id;
    S.tiles[i].terr = "grass";
    S.stations.push(s);
    RC.R.invalidate();
    return s;
  }

  function toast(msg, kind) { toastFn(msg, kind); }

  function start(def, opts) {
    init(def, opts);
    RC.R.buildStatic(S);
    return S;
  }

  function update(dt) {
    if (S.status !== "play") return;
    if (S.paused) return;
    const mult = S.speed;
    dt = Math.min(0.05, dt) * mult;
    S.elapsed += dt; S.time += dt;
    if (S.comboT > 0) { S.comboT -= dt; if (S.comboT <= 0) { S.combo = 0; S.comboMul = 1; } }
    if (S.intro > 0) S.intro -= dt;

    // 화물 생산 — 원료를 받은 가공역은 다음 가공이 25% 빠릅니다
    S.stations.forEach((s) => {
      const hot = (s.hot || 0) > 0 && RC.STATION[s.type].needs.length;
      s.t -= dt * (hot ? 1.25 : 1);
      if (s.hot > 0) s.hot = Math.max(0, s.hot - dt);
      // 가득 찬 역은 잠시 버팁니다 — 6초마다 하나씩 잃습니다 (한꺼번에 쏟아지지 않게)
      // 무한 배차 3분 이후에는 8초에 하나로 늦춰, 후반에도 배차로 만회할 여지를 남깁니다
      const overGap = (S.mode === "endless" && S.elapsed >= (S.def.relaxAt || 180)) ? (S.def.relaxGap || 8) : 6;
      if (s.out.length >= s.cap) {
        s.fullT = (s.fullT || 0) + dt;
        if (s.fullT >= overGap) { s.fullT = 0; loseOne(s); }
        if (s.t <= 0) s.t = (S.def.rate * S.rateMul) || 2;
      } else s.fullT = 0;
      if (s.t <= 0) {
        const warm = S.elapsed < 32 ? 1.8 - 0.8 * Math.min(1, S.elapsed / 32) : 1;
        // 무한 배차 후반 — 역이 늘수록 생산이 조금씩 느려져 마지막 1분을 버틸 여지를 만듭니다
        s.t = (S.def.rate * S.rateMul * warm) * (S.mode === "endless" ? Math.max(S.def.rateFloor || 0.78, 1 - S.elapsed / 900) : 1);
        s.cycle = s.t;
        produce(s);
      }
    });
    maybeRush(dt);

    // 무한 모드 — 역 등장
    if (S.mode === "endless") {
      const ED = RC.ENDLESS;
      S.spawnT += dt;
      S.capT = (S.capT || 0) + dt;
      if (S.capT >= (S.def.capEvery || ED.capEvery)) {
        S.capT = 0;
        let n = 0;
        S.stations.forEach((st) => { if (st.cap < (S.def.capMax || ED.capMax)) { st.cap += (S.def.capStep || 1); n++; } });
        if (n) toast("물류 확장 — 역 대기 한도 +1", "info");
      }
      if (S.spawnT > (S.def.spawnEvery || ED.spawnEvery) && S.spawnIdx < (S.def.spawn || []).length) {
        S.spawnT = 0;
        const sp = S.def.spawn[S.spawnIdx++];
        const st = addStation(sp[0], sp[1], sp[2]);
        if (st) {
          st.t = 1.2;
          toast("새 역 — " + st.name + " · " + RC.STATION[sp[2]].name, "good");
          sfx("whistle");
        }
      }
      if (!S.relaxAnnounced && S.elapsed >= (S.def.relaxAt || 180)) {
        S.relaxAnnounced = 1;
        toast("3분 경과 — 적체 손실이 8초에 하나로 느려집니다", "info");
      }
      if (S.lost >= S.lostLimit) { endGame("lost"); return; }
    }

    // 기차
    for (let i = 0; i < S.trains.length; i++) updateTrain(S.trains[i], dt);

    if (S.lost >= S.lostLimit) { endGame("lost"); return; }
    // 시간
    if (S.time >= S.limit) {
      if (S.def.goal && S.delivered < S.def.goal) endGame("lost");
      else endGame("won");
    }
    // 목표
    if (S.def.goal && S.delivered >= S.def.goal) endGame("won");
  }

  function produce(s) {
    // 선로가 닿지 않은 역은 조용합니다 — 연결하면 그때부터 화물이 쌓입니다
    if (!S.tiles[s.tile].dirs) return;
    const makes = RC.STATION[s.type].makes;
    const consumers = S.stations.filter((o) => o !== s && RC.STATION[o.type].needs.indexOf(makes) >= 0 && BFS_OR_NULL(s.tile, o.tile) != null);
    if (!consumers.length) return;
    if (s.out.length >= s.cap) return;
    // 소비처 고르기 — 가까운 곳, 이미 몰린 곳은 피함
    let best = null, bestScore = 1e9;
    consumers.forEach((c) => {
      const dd = BFS_OR_NULL(s.tile, c.tile);
      if (dd == null) return;
      const inbound = c.inbound[makes] || 0;
      const sc = dd + inbound * 4 + seedRnd() * 1.6;
      if (sc < bestScore) { bestScore = sc; best = c; }
    });
    if (!best) return;
    const dd = BFS_OR_NULL(s.tile, best.tile);
    const c = { kind: makes, dest: best.id, from: s.id, born: S.elapsed, dist: dd == null ? 0 : dd };
    s.out.push(c);
    best.inbound[makes] = (best.inbound[makes] || 0) + 1;
  }
  function BFS_OR_NULL(a, b) { const p = bfs(a, b); return p ? p.length - 1 : null; }

  function loseOne(s) {
    if (!s.out.length) return;
    const gone = s.out.shift();
    if (gone && gone.dest != null && S.stations[gone.dest]) {
      S.stations[gone.dest].inbound[gone.kind] = Math.max(0, (S.stations[gone.dest].inbound[gone.kind] || 1) - 1);
    }
    S.lost++; s.lost++;
    s.bounce = 0.35; sfx("overflow");
    RC.R.popup(s.x + 0.5, s.y, "적체!", "#ff6a52", 13);
    RC.R.dust(s.x + 0.5, s.y + 0.4);
    if (S.lost === 1) toast("적체! 화물이 넘치면 사라집니다 — 기차나 선로를 늘리세요", "bad");
  }

  function deliverableHere(s) {
    // 이 역에서 실을 수 있는 화물 — 목적지 역까지 선로가 이어진 것
    const reach = {};
    return s.out.filter((c) => {
      if (reach[c.dest] == null) reach[c.dest] = !!bfs(s.tile, S.stations[c.dest].tile);
      return reach[c.dest];
    });
  }

  function pathVia(cur, bit, goal) {
    const t = S.tiles[cur];
    const [dx, dy] = RC.dirVec(bit);
    const nx = t.x + dx, ny = t.y + dy;
    if (!inb(nx, ny)) return null;
    const nb = idx(nx, ny);
    if (!(S.tiles[nb].dirs & RC.OPP[bit])) return null;
    const p = bfs(nb, goal);
    if (!p) return null;
    return [cur].concat(p);
  }

  function pickJob(tr) {
    const s = stationAt(idx(tr.tx, tr.ty));
    if (!s) return false;
    const cand = deliverableHere(s);
    if (cand.length) {
      // 가장 많이 쌓인 목적지
      const groups = {};
      cand.forEach((c) => { groups[c.dest] = groups[c.dest] || []; groups[c.dest].push(c); });
      let dest = -1, bestN = -1;
      Object.keys(groups).forEach((k) => {
        const n = groups[k].length;
        if (n > bestN) { bestN = n; dest = +k; }
      });
      const take = groups[dest].slice(0, Math.max(1, trainCap(tr) - tr.cargo.length));
      take.forEach((c) => {
        const i = s.out.indexOf(c);
        if (i >= 0) s.out.splice(i, 1);
        tr.cargo.push(c);
        S.stations[dest].inbound[c.kind] = Math.max(0, (S.stations[dest].inbound[c.kind] || 1) - 1);
      });
      tr.target = dest; tr.waitDest = dest;
      const path = bfs(s.tile, S.stations[dest].tile);
      if (!path) return false;
      tr.path = path; tr.node = 0; tr.prog = 0;
      tr.state = "load"; tr.loadT = 0.45;
      s.bounce = 0.3;
      RC.R.coinBurst(s.x + 0.5, s.y + 0.05, 2);
      sfx("chuff");
      return true;
    }
    // 이 역에 실을 게 없다 — 가장 가까운 화물 있는 역으로 빈차 이동
    const d = distMap(s.tile);
    let target = null, best = 1e9;
    S.stations.forEach((o) => {
      if (o === s || !o.out.length) return;
      const ok = o.out.some((c) => !!bfs(o.tile, S.stations[c.dest].tile));
      if (!ok) return;
      const dd = d[o.tile];
      if (dd >= 0 && dd < best) { best = dd; target = o; }
    });
    if (target) {
      const path = bfs(s.tile, target.tile);
      if (path && path.length > 1) {
        tr.path = path; tr.node = 0; tr.prog = 0; tr.state = "haul"; tr.target = -1; tr.waitDest = target.id;
        return true;
      }
    }
    tr.state = "idle"; tr.wait = 0.9;
    return false;
  }

  function updateTrain(tr, dt) {
    if (tr.hold) return;
    if (tr.alert > 0) tr.alert = Math.max(0, tr.alert - dt);
    if (tr.showInfo > 0 && !(RC.R.overlayBlocked && RC.R.overlayBlocked())) tr.showInfo -= dt;
    if (tr.state === "idle") {
      // 선로가 없는 역에 남겨진 기차는 가까운 연결역으로 옮겨 갑니다 (차량기지 출발)
      const here = S.tiles[idx(tr.tx, tr.ty)];
      if (here && !here.dirs) {
        let best = null, bd = 1e9;
        S.stations.forEach((st) => {
          if (!S.tiles[st.tile].dirs) return;
          const dd = Math.abs(st.x - tr.tx) + Math.abs(st.y - tr.ty);
          if (dd < bd) { bd = dd; best = st; }
        });
        if (best) {
          tr.tx = best.x; tr.ty = best.y; tr.x = best.x + 0.5; tr.y = best.y + 0.5;
          tr.path = []; tr.wait = 0.5;
          RC.R.dust(tr.x, tr.y);
          if (!S.relocToast) { S.relocToast = 1; toast("차량기지에서 기차가 출발했습니다 — " + best.name, "info"); }
        }
      }
      tr.wait -= dt;
      if (tr.smokeT <= 0) { tr.smokeT = 2.1; if (Math.random() < 0.6) RC.R.smoke(tr.x - 0.2, tr.y - 0.3, tr.facing, true); }
      if (tr.wait <= 0) pickJob(tr);
      return;
    }
    if (tr.state === "load") {
      tr.loadT -= dt;
      if (tr.loadT <= 0) { tr.state = "move"; tr.prog = 0; }
      return;
    }
    if (tr.state === "deliver") {
      tr.loadT -= dt;
      if (tr.loadT <= 0) {
        unload(tr);
        tr.state = "idle"; tr.wait = 0.35;
        pickJob(tr);
      }
      return;
    }
    if (tr.state !== "move" && tr.state !== "haul") return;
    if (!tr.path || tr.path.length < 2) { tr.state = "idle"; tr.wait = 0.4; return; }

    const speed = RC.TRAIN_SPEED * (tr.express ? RC.EXPRESS_MUL : 1) * S.speedMul;
    const step = speed * dt;
    tr.prog += step;
    while (tr.prog >= 1) {
      tr.prog -= 1;
      tr.node++;
      if (tr.node >= tr.path.length) {
        arrive(tr);
        if (tr.state !== "move" && tr.state !== "haul") return;
        if (!tr.path || tr.node >= tr.path.length) { tr.state = "idle"; tr.wait = 0.4; return; }
      }
      const curI = tr.path[tr.node], cur = S.tiles[curI];
      tr.tx = cur.x; tr.ty = cur.y;
      // 분기점 — 플레이어가 정한 방향이 있으면 그쪽으로
      if (cur.pref && (tr.state === "move" || tr.state === "haul") && tr.node > 0) {
        const goal = tr.state === "move" ? S.stations[tr.target].tile : tr.path[tr.path.length - 1];
        const via = pathVia(curI, cur.pref, goal);
        if (via && via.length <= (tr.path.length - tr.node) + 3) {
          tr.path = via; tr.node = 0; tr.prog = 0;
          if (tr.swT == null || S.elapsed - tr.swT > 3) {
            tr.swT = S.elapsed;
            RC.R.popup(cur.x + 0.5, cur.y - 0.2, "분기 " + dirName(cur.pref), "#ffe6a0", 10);
            sfx("sw");
          }
        }
      }
    }
    const a = S.tiles[tr.path[Math.max(0, tr.node - 1)]], b = S.tiles[tr.path[Math.min(tr.path.length - 1, tr.node)]];
    const t = Math.min(1, tr.prog);
    tr.x = a.x + 0.5 + ((b.x - a.x) * t);
    tr.y = a.y + 0.5 + ((b.y - a.y) * t);
    const dx = b.x - a.x, dy = b.y - a.y;
    tr.dir = [dx, dy];
    tr.facing = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "e" : "w") : (dy > 0 ? "s" : "n");
    // 연기·칙칙폭폭
    tr.smokeT -= dt;
    if (tr.smokeT <= 0) {
      tr.smokeT = tr.express ? 0.11 : 0.19;
      const [vx, vy] = RC.dirVec({ e: 4, w: 64, n: 1, s: 16 }[tr.facing]);
      RC.R.smoke(tr.x - vx * 0.35, tr.y - vy * 0.35 - 0.15, tr.facing, false, tr.express);
      if (tr.express) RC.R.smoke(tr.x - vx * 0.5, tr.y - vy * 0.5 - 0.05, tr.facing, true, true);
      if (Math.random() < (tr.express ? 0.7 : 0.5)) sfx("chuff");
    }
    // 교행 경고
    S.trains.forEach((o) => {
      if (o === tr || tr.alert > 0.6) return;
      const dx2 = tr.x - o.x, dy2 = tr.y - o.y;
      if (Math.abs(dx2) < 0.7 && Math.abs(dy2) < 0.7) {
        const headOn = (tr.dir[0] * o.dir[0] + tr.dir[1] * o.dir[1]) < 0;
        if (headOn && (o.state === "move" || o.state === "haul")) {
          tr.alert = 1.2; o.alert = 1.2;
          tr.prog = Math.max(0, tr.prog - 0.15); o.prog = Math.max(0, o.prog - 0.15);
          sfx("horn");
          RC.R.spark(tr.x, tr.y, 5, "#fff2c0");
        }
      }
    });
    // 역 통과
    const st = stationAt(idx(Math.round(tr.x - 0.5), Math.round(tr.y - 0.5)));
    if (st && st.id !== S.selectedStation) st.glow = Math.max(st.glow, 0.15);
  }

  function arrive(tr) {
    const t = S.tiles[tr.path[tr.path.length - 1]];
    tr.tx = t.x; tr.ty = t.y; tr.x = t.x + 0.5; tr.y = t.y + 0.5;
    const st = stationAt(idx(t.x, t.y));
    if (tr.state === "move" && st && st.id === tr.target) {
      tr.state = "deliver"; tr.loadT = 0.5;
      return;
    }
    if (st) {
      tr.state = "idle"; tr.wait = 0.3;
      pickJob(tr);
      return;
    }
    tr.state = "idle"; tr.wait = 0.4;
  }

  function unload(tr) {
    const t = S.tiles[tr.path[tr.path.length - 1]];
    const st = stationAt(idx(t.x, t.y));
    if (!st) return;
    const keep = [];
    let pay = 0, n = 0;
    tr.cargo.forEach((c) => {
      if (c.dest === st.id) {
        const from = S.stations[c.from];
        const dNow = from ? BFS_OR_NULL(from.tile, st.tile) : 0;
        const dist = dNow == null ? (c.dist || 0) : dNow;
        pay += Math.round((RC.PAY_BASE + dist * RC.PAY_PER_TILE) * S.payMul * S.comboMul);
        n++;
        S.delivered++; st.bounce = 0.35;
        // 가공역 — 원료가 도착하면 화로가 달아오릅니다
        if (RC.STATION[st.type].needs.indexOf(c.kind) >= 0 && RC.STATION[st.type].needs.length) {
          st.hot = 3.2;
          RC.R.spark(st.x + 0.5, st.y - 0.1, 4, "#ffb060");
        }
        // 특송 — 지금 이 역·이 화물이 걸려 있으면
        if (S.rush && S.rush.st === st.id && S.rush.kind === c.kind) {
          S.rush.got++;
          RC.R.popup(st.x + 0.5, st.y - 0.62, "특송 " + S.rush.got + "/" + S.rush.need, "#ffd25e", 12);
          if (S.rush.got >= S.rush.need) rushDone(st);
        }
        RC.R.popup(st.x + 0.5, st.y - 0.3, "+" + Math.round((RC.PAY_BASE + dist * RC.PAY_PER_TILE) * S.payMul * S.comboMul) + " G", "#ffe08a", 12);
        RC.R.coinBurst(st.x + 0.5, st.y + 0.1, 5);
      } else keep.push(c);
    });
    tr.cargo = keep;
    tr.waitDest = null;
    if (n > 0) {
      S.combo = S.comboT > 0 ? S.combo + 1 : 1;
      S.comboT = 4.2;
      S.comboMul = Math.min(2, 1 + Math.max(0, S.combo - 1) * 0.12);
      S.money += pay;
      S.stats.earned += pay; S.stats.deliveries += n;
      sfx(n > 1 ? "combo" : "deliver");
      sfx("coin");
      if (!S.firstPay) { S.firstPay = 1; toast("첫 배달 — 골드로 기차나 화차를 늘려 보세요", "good"); }
      if (S.combo >= 5 && S.combo % 5 === 0) toast("연속 배달 ×" + (Math.round(S.comboMul * 100) / 100) + " — " + S.combo + "연속", "good");
      st.glow = 1;
      if (S.def.goal && S.directed === undefined) {}
    }
  }

  function endGame(result) {
    if (S.status !== "play") return;
    S.status = result;
    let stars = 0;
    if (result === "won") {
      stars = 1;
      if (S.lost === 0) stars++;
      if (S.time <= S.limit * 0.74) stars++;
    }
    S.stars = stars;
    if (result === "won") sfx("win"); else sfx("fail");
    if (RC.UI && RC.UI.onEnd) RC.UI.onEnd(result, stars);
  }

  // ── 선로 짓기 ──────────────────────────────────────────
  function tileAt(px, py) {
    const v = RC.R.view();
    const x = Math.floor((px - v.ox) / v.z), y = Math.floor((py - v.oy) / v.z);
    if (!inb(x, y)) return -1;
    return idx(x, y);
  }

  function canStart(i) {
    if (i < 0) return false;
    const t = S.tiles[i];
    return t.st != null || t.dirs !== 0;
  }

  function startDrag(i) {
    if (i < 0 || !canStart(i)) return false;
    const t = S.tiles[i];
    S.drag = { start: { x: t.x, y: t.y }, path: [{ x: t.x, y: t.y }], cost: 0, valid: false, end: null, remove: S.tool === "remove" };
    computeDrag();
    return true;
  }

  function stepLine(x0, y0, x1, y1) {
    // L자 + 대각선 — 꺾임 최소
    return RC.pathL(x0, y0, x1, y1).filter((p) => RC.bitBetween(x0, y0, p.x, p.y) || true).slice(0, 26);
  }

  function stepLineOld(x0, y0, x1, y1) {
    const out = [];
    let x = x0, y = y0;
    const dx = Math.abs(x1 - x0), dy = Math.abs(y1 - y0);
    const sx = x1 > x0 ? 1 : -1, sy = y1 > y0 ? 1 : -1;
    let err = dx - dy;
    let guard = 0;
    while ((x !== x1 || y !== y1) && guard++ < 40) {
      const e2 = 2 * err;
      if (e2 > -dy) { err -= dy; x += sx; }
      if (e2 < dx) { err += dx; y += sy; }
      out.push({ x, y });
    }
    return out;
  }

  function extendDrag(i) {
    if (!S.drag) return;
    const t = S.tiles[i], d = S.drag;
    const last = d.path[d.path.length - 1];
    if (last.x === t.x && last.y === t.y) return;
    const steps = stepLine(last.x, last.y, t.x, t.y);
    for (const s of steps) {
      if (!inb(s.x, s.y)) break;
      if (d.path.some((p) => p.x === s.x && p.y === s.y)) break;
      d.path.push({ x: s.x, y: s.y });
    }
    computeDrag();
  }

  function computeDrag() {
    const d = S.drag; if (!d) return;
    let cost = 0;
    for (let i = 1; i < d.path.length; i++) {
      const p = d.path[i], t = S.tiles[idx(p.x, p.y)];
      if (t.st != null) continue;
      if (t.dirs) continue; // 이미 깔린 선로는 무료
      cost += RC.TERRAIN[t.terr].cost;
    }
    if (d.remove) {
      cost = 0;
      for (let i = 0; i < d.path.length; i++) {
        const p = d.path[i], t = S.tiles[idx(p.x, p.y)];
        if (t.st != null || !t.dirs) continue;
        cost += Math.round(RC.TERRAIN[t.terr].cost * 0.6);
      }
    }
    d.cost = cost;
    const last = d.path[d.path.length - 1];
    const lt = S.tiles[idx(last.x, last.y)];
    d.end = { x: last.x, y: last.y };
    d.valid = d.path.length > 1 && (lt.st != null || lt.dirs !== 0) && cost <= S.money;
    d.dangling = d.path.length > 1 && !(lt.st != null || lt.dirs !== 0);
  }

  function endDrag() {
    const d = S.drag;
    S.drag = null;
    if (!d) return false;
    if (d.remove) {
      if (!d.path.length) return false;
      let refund = 0, n = 0;
      d.path.forEach((p) => {
        const i = idx(p.x, p.y), t = S.tiles[i];
        if (t.st != null || !t.dirs) return;
        refund += Math.round(RC.TERRAIN[t.terr].cost * 0.6);
        clearTileDirs(i); n++;
      });
      if (n) {
        S.money += refund; S.stats.spent -= refund;
        rebuildAndRepair();
        RC.R.spark(d.end.x + 0.5, d.end.y + 0.5, 8, "#d8c8a8");
        RC.R.popup(d.end.x + 0.5, d.end.y, "+" + refund + " G", "#cfe8b0", 11);
        sfx("hammer");
        toast(n + "칸 철거 · " + refund + " G 환불", "info");
      }
      return n > 0;
    }
    if (!d.valid) {
      if (d.path.length > 1 && d.dangling) toast("선로 끝은 역이나 다른 선로에 닿아야 합니다", "bad");
      else if (d.cost > S.money) toast("예산이 부족합니다 — " + d.cost + " G 필요", "bad");
      if (d.path.length > 1) sfx("error");
      return false;
    }
    // 커밋
    const before = stationPairsConnected();
    // 새로 깔리는 칸 수 — 비트를 채우기 전에 세어야 합니다 (역 칸 제외)
    let newTiles = 0;
    for (let i = 1; i < d.path.length; i++) {
      const p = d.path[i], t2 = S.tiles[idx(p.x, p.y)];
      if (!t2.dirs && t2.st == null) newTiles++;
    }
    for (let i = 1; i < d.path.length; i++) {
      const a = d.path[i - 1], b = d.path[i];
      const ia = idx(a.x, a.y), ib = idx(b.x, b.y);
      const bit = RC.bitBetween(a.x, a.y, b.x, b.y);
      if (!bit) continue;
      const ta = S.tiles[ia], tb = S.tiles[ib];
      if (!(ta.dirs & bit)) ta.dirs |= bit;
      if (!(tb.dirs & RC.OPP[bit])) tb.dirs |= RC.OPP[bit];
      if (ta.terr === "water" && !(ta.dirs & bit)) {}
    }
    S.money -= d.cost; S.stats.spent += d.cost; S.stats.rails += newTiles;
    rebuildAndRepair();
    // 연출 — 선로를 따라 스파크
    for (let i = 0; i < d.path.length; i += 1) {
      const p = d.path[i];
      RC.R.spark(p.x + 0.5, p.y + 0.5, i === d.path.length - 1 ? 10 : 2, "#ffe6a0");
    }
    sfx("hammer"); sfx("whistle");
    const after = stationPairsConnected();
    if (after > before) {
      RC.R.popup(d.end.x + 0.5, d.end.y - 0.4, "노선 개통!", "#bff0a8", 13);
      S.trains.forEach((t) => { if (t.state === "idle") t.wait = Math.min(t.wait, 0.1); });
      if (S.tutorial) S.tutorial = false;
    } else {
      RC.R.popup(d.end.x + 0.5, d.end.y - 0.4, "-" + d.cost + " G", "#ffe6c0", 11);
    }
    return true;
  }

  function clearTileDirs(i) {
    const t = S.tiles[i];
    if (!t.dirs) return;
    for (let k = 0; k < 8; k++) {
      const bit = RC.ADJ[k][2];
      if (!(t.dirs & bit)) continue;
      const nx = t.x + RC.ADJ[k][0], ny = t.y + RC.ADJ[k][1];
      if (inb(nx, ny)) {
        const n = S.tiles[idx(nx, ny)];
        n.dirs &= ~RC.OPP[bit];
      }
    }
    t.dirs = 0; t.pref = null;
  }

  function rebuildAndRepair() {
    RC.R.invalidate();
    S.trains.forEach((tr) => {
      const i = idx(tr.tx, tr.ty);
      const t = S.tiles[i];
      if (t.dirs || t.st != null) {
        // 경로가 끊겼으면 다시 계획
        if (tr.path && tr.path.length > 1) {
          const end = tr.path[tr.path.length - 1];
          if (!S.tiles[end].dirs && S.tiles[end].st == null) { tr.path = []; tr.state = "idle"; tr.wait = 0.2; }
        }
        return;
      }
      // 선로가 사라진 자리 — 가장 가까운 역으로
      let best = null, bd = 1e9;
      S.stations.forEach((s) => { const d = Math.abs(s.x - tr.tx) + Math.abs(s.y - tr.ty); if (d < bd) { bd = d; best = s; } });
      if (best) { tr.tx = best.x; tr.ty = best.y; tr.x = best.x + 0.5; tr.y = best.y + 0.5; tr.path = []; tr.state = "idle"; tr.wait = 0.4; }
    });
  }

  function stationPairsConnected() {
    let n = 0;
    for (let i = 0; i < S.stations.length; i++) {
      for (let j = i + 1; j < S.stations.length; j++) {
        if (bfs(S.stations[i].tile, S.stations[j].tile)) n++;
      }
    }
    return n;
  }

  // ── 상호작용 ───────────────────────────────────────────
  function tapTile(i) {
    if (i < 0) return;
    const t = S.tiles[i];
    const st = stationAt(i);
    const tr = trainAt(t.x, t.y);
    if (tr) {
      const wasSel = S.selectedTrain === tr.id;
      S.selectedTrain = tr.id; S.selectedStation = -1; tr.showInfo = 3.2;
      const dest = tr.cargo.length ? S.stations[tr.cargo[0].dest] : (tr.waitDest != null ? S.stations[tr.waitDest] : null);
      if (dest) dest.glow = 1;
      if (wasSel) {
        tr.hold = !tr.hold;
        sfx("brake");
        toast(tr.hold ? "열차 정지" + (dest ? " — " + dest.name + "행" : "") : "열차 출발", "info");
      } else sfx("click");
      return;
    }
    if (st) { S.selectedStation = S.selectedStation === st.id ? -1 : st.id; S.selectedTrain = null; sfx("click"); return; }
    const j = junctionDirs(t);
    if (j.length >= 3) {
      // 분기 방향 순환
      const opts = [null].concat(j);
      const cur = opts.indexOf(t.pref);
      t.pref = opts[(cur + 1) % opts.length];
      RC.R.invalidate(); sfx("sw");
      toast(t.pref ? "분기 — " + dirName(t.pref) + " 방향 우선" : "분기 — 자동", "info");
      return;
    }
    S.selectedStation = -1; S.selectedTrain = -1;
  }

  function cycleJunction(tileIdx) {
    const t = S.tiles[tileIdx];
    if (!t) return null;
    const dirs = junctionDirs(t);
    if (dirs.length < 3) return null;
    const opts = [null].concat(dirs);
    const cur = opts.indexOf(t.pref);
    t.pref = opts[(cur + 1) % opts.length];
    RC.R.invalidate();
    sfx("sw");
    toast("분기 — " + (t.pref ? dirName(t.pref) + " 방향" : "자동"), "info");
    return t.pref;
  }

  function dirName(bit) {
    return { 1: "북", 2: "북동", 4: "동", 8: "남동", 16: "남", 32: "남서", 64: "서", 128: "북서" }[bit] || "";
  }

  function junctionDirs(t) {
    const out = [];
    for (let k = 0; k < 8; k++) if (t.dirs & RC.ADJ[k][2]) out.push(RC.ADJ[k][2]);
    return out;
  }

  function trainAt(x, y) {
    return S.trains.find((tr) => Math.abs(tr.x - (x + 0.5)) < 0.55 && Math.abs(tr.y - (y + 0.5)) < 0.55);
  }

  function buyTrain() {
    if (S.status !== "play") return false;
    if (S.money < S.trainCost) { sfx("error"); toast("골드가 부족합니다 — 기차 " + S.trainCost + " G", "bad"); return false; }
    let best = null;
    S.stations.forEach((s) => {
      if (!S.tiles[s.tile].dirs) return;
      if (!best || s.out.length > best.out.length) best = s;
    });
    if (!best) best = S.stations[0];
    if (!best) return false;
    S.money -= S.trainCost; S.stats.spent += S.trainCost; S.stats.trains++;
    const tr = makeTrain(best.tile);
    S.trains.push(tr);
    sfx("buy"); sfx("whistle");
    toast("기관차 추가 — " + best.name + "에 배치", "good");
    RC.R.popup(best.x + 0.5, best.y - 0.6, "기차 +1", "#bff0a8", 12);
    // 무한 배차는 역이 계속 늘어 기차 대수가 곧 배차력 — 인상 폭을 완만하게
    S.trainCost = Math.round(S.trainCost * (S.def.trainGrowth || 1.5));
    return true;
  }

  function buyWagon() {
    if (S.status !== "play") return false;
    if (S.wagonLv >= 3) { toast("화차는 3칸까지 늘릴 수 있습니다", "info"); return false; }
    if (S.money < S.wagonCost) { sfx("error"); toast("골드가 부족합니다 — 화차 " + S.wagonCost + " G", "bad"); return false; }
    S.money -= S.wagonCost; S.stats.spent += S.wagonCost; S.stats.wagons++;
    S.wagonLv++; S.capacity++;
    S.wagonCost = Math.round(S.wagonCost * 1.6);
    sfx("buy");
    toast("화차 +1 — 기차 한 대가 화물 " + S.capacity + "개를 싣습니다", "good");
    return true;
  }

  // ── 열차 개조 ─────────────────────────────────────────
  function findTrain(id) { return S.trains.find((t) => t.id === id) || null; }

  function upgradeExpress(id) {
    const tr = findTrain(id);
    if (!tr || S.status !== "play") return false;
    if (tr.express) { toast("이미 급행 기관차입니다", "info"); return false; }
    const cost = RC.expressCost(S.def);
    if (S.money < cost) { sfx("error"); toast("골드가 부족합니다 — 급행 개조 " + cost + " G", "bad"); return false; }
    S.money -= cost; S.stats.spent += cost; S.stats.express = (S.stats.express || 0) + 1;
    tr.express = true; tr.smokeT = 0.05;
    sfx("buy"); sfx("whistle");
    RC.R.spark(tr.x, tr.y, 12, "#ffd25e");
    RC.R.popup(tr.x, tr.y - 0.7, "급행 개조", "#ffe08a", 13);
    toast(tr.num + "번 열차 — 급행 기관차 (속도 +45%)", "good");
    return true;
  }

  function upgradeTrainWagon(id) {
    const tr = findTrain(id);
    if (!tr || S.status !== "play") return false;
    if (tr.extraCap >= 2) { toast("열차마다 적재 칸은 2칸까지입니다", "info"); return false; }
    const cost = RC.trainWagonCost(S.def, tr.extraCap);
    if (S.money < cost) { sfx("error"); toast("골드가 부족합니다 — 적재 칸 " + cost + " G", "bad"); return false; }
    S.money -= cost; S.stats.spent += cost;
    tr.extraCap++;
    sfx("buy");
    RC.R.popup(tr.x, tr.y - 0.7, "적재 +1", "#bff0a8", 12);
    toast(tr.num + "번 열차 — 화물 " + trainCap(tr) + "칸", "good");
    return true;
  }

  function trainInfo(id) {
    const tr = findTrain(id);
    if (!tr) return null;
    const dest = tr.cargo.length ? S.stations[tr.cargo[0].dest] : (tr.waitDest != null ? S.stations[tr.waitDest] : null);
    const here = stationAt(idx(tr.tx, tr.ty));
    return {
      id: tr.id, num: tr.num, express: tr.express, extraCap: tr.extraCap,
      cap: trainCap(tr), cargo: tr.cargo.map((c) => c.kind), hold: !!tr.hold,
      state: tr.state, here: here ? here.name : "선로",
      dest: dest ? dest.name : "",
      expressCost: RC.expressCost(S.def), wagonCost: RC.trainWagonCost(S.def, tr.extraCap),
      wagonMax: tr.extraCap >= 2
    };
  }

  // ── 특송 요청 — 제한 시간 안에 그 역으로 화물을 넣으면 보너스
  function rushDone(st) {
    const r = S.rush;
    if (!r) return;
    const bonus = r.bonus;
    S.money += bonus; S.stats.earned += bonus; S.rushDone++;
    S.combo = S.comboT > 0 ? S.combo + 1 : Math.max(1, S.combo);
    S.comboT = 4.5;
    S.comboMul = Math.min(2, 1 + Math.max(0, S.combo - 1) * 0.12);
    S.lastRush = { name: st.name, bonus: bonus, t: S.elapsed };
    RC.R.popup(st.x + 0.5, st.y - 0.85, "특송 완수 +" + bonus + " G", "#ffd25e", 14);
    RC.R.coinBurst(st.x + 0.5, st.y - 0.2, 10);
    RC.R.spark(st.x + 0.5, st.y - 0.2, 10, "#ffd25e");
    st.glow = 1; st.bounce = 0.35;
    sfx("star"); sfx("combo");
    toast("특송 완수 — " + st.name + " · +" + bonus + " G", "good");
    S.rush = null;
    S.rushT = 20 + seedRnd() * 10;
  }

  function rushAllowed() {
    return S.mode === "endless" || (S.mode === "campaign" && S.stageIndex >= 3);
  }

  function maybeRush(dt) {
    if (!rushAllowed() || S.status !== "play") return;
    if (S.rush) {
      S.rush.left -= dt;
      if (S.rush.left <= 0) {
        const st = S.stations[S.rush.st];
        S.rush = null; S.rushT = 16 + seedRnd() * 8;
        if (st) RC.R.popup(st.x + 0.5, st.y - 0.5, "특송 시간 초과", "#c9b48d", 11);
      }
      return;
    }
    S.rushT -= dt;
    if (S.rushT > 0) return;
    S.rushT = 4;
    const cands = [];
    S.stations.forEach((st) => {
      if (!S.tiles[st.tile].dirs) return;
      RC.STATION[st.type].needs.forEach((kind) => {
        const producers = S.stations.filter((o) => RC.STATION[o.type].makes === kind && bfs(o.tile, st.tile));
        if (producers.length) cands.push({ st: st, kind: kind });
      });
    });
    if (!cands.length) return;
    const pick = cands[Math.floor(seedRnd() * cands.length) % cands.length];
    const need = 2;
    S.rush = {
      st: pick.st.id, kind: pick.kind, need: need, got: 0,
      dur: S.master ? 13 : 15, left: S.master ? 13 : 15,
      bonus: 50 + 12 * Math.max(0, S.stageIndex) + Math.round(20 * (S.payMul - 1))
    };
    toast("특송 — " + RC.CARGO[pick.kind].name + " " + need + "개 → " + pick.st.name, "good");
    sfx("whistle");
    pick.st.glow = 1;
  }

  function capCost(st) {
    return 70 + Math.max(0, st.cap - (S.def.cap || RC.CAP)) * 55;
  }

  function upgradeStation(id) {
    const st = S.stations[id];
    if (!st || S.status !== "play") return false;
    const capMax = S.mode === "endless" ? (S.def.capMax || RC.ENDLESS.capMax) : 12;
    if (st.cap >= capMax) { toast("대기 한도는 " + capMax + "칸까지입니다", "info"); return false; }
    const cost = capCost(st);
    if (S.money < cost) { sfx("error"); toast("골드가 부족합니다 — 한도 확장 " + cost + " G", "bad"); return false; }
    S.money -= cost; S.stats.spent += cost;
    st.cap++; st.bounce = 0.35; st.glow = 1;
    st.t = Math.max(st.t, 0.6);
    sfx("buy"); sfx("deliver");
    RC.R.popup(st.x + 0.5, st.y - 0.5, "한도 +1", "#bff0a8", 12);
    toast(st.name + " 대기 한도 " + st.cap + "칸", "good");
    return true;
  }

  function setTool(t) { S.tool = t; S.drag = null; }
  function cancelDrag() { S.drag = null; }
  function setSpeed(v) { S.speed = v; S.paused = false; }
  function togglePause() { S.paused = !S.paused; if (S.paused) S.drag = null; }

  function stationInfo(id) {
    const s = S.stations[id];
    if (!s) return null;
    const groups = {};
    s.out.forEach((c) => { groups[c.dest] = groups[c.dest] || { n: 0, kind: c.kind }; groups[c.dest].n++; });
    return {
      id, name: s.name, type: s.type, typeName: RC.STATION[s.type].name,
      makes: RC.STATION[s.type].makes, needs: RC.STATION[s.type].needs,
      out: s.out.length, cap: s.cap, capCost: capCost(s),
      junction: junctionDirs(S.tiles[s.tile]).length >= 3, pref: S.tiles[s.tile].pref,
      prefName: S.tiles[s.tile].pref ? dirName(S.tiles[s.tile].pref) : "자동",
      dests: Object.keys(groups).map((k) => ({ name: S.stations[k].name, n: groups[k].n, kind: groups[k].kind }))
    };
  }

  // ── 저장 / 복원 — 새로고침해도 판이 그대로 이어집니다 ─────────
  const RUN_V = 2;
  function cargoOut(c) { return [c.kind, c.dest, c.from, Math.round((c.born || 0) * 10) / 10, c.dist || 0]; }
  function cargoIn(a) { return { kind: a[0], dest: a[1], from: a[2], born: a[3], dist: a[4] }; }

  function snapshot() {
    if (!S.def || S.status !== "play") return null;
    const tiles = new Array(S.tiles.length);
    for (let i = 0; i < S.tiles.length; i++) {
      const t = S.tiles[i];
      tiles[i] = [t.dirs | 0, t.pref == null ? 0 : t.pref, t.st == null ? -1 : t.st, t.terr];
    }
    return {
      v: RUN_V, at: Date.now(), mode: S.mode, stageIndex: S.stageIndex, master: !!S.master,
      seed: S.seed, dayKey: S.dayKey,
      opts: { rateMul: S.rateMul, payMul: S.payMul, speedMul: S.speedMul, tutorial: !!S.tutorial },
      state: {
        money: S.money, delivered: S.delivered, lost: S.lost, time: S.time, limit: S.limit,
        combo: S.combo, comboT: S.comboT, comboMul: S.comboMul, stats: S.stats,
        wagonLv: S.wagonLv, capacity: S.capacity, trainCost: S.trainCost, wagonCost: S.wagonCost,
        cap: S.cap, spawnT: S.spawnT, spawnIdx: S.spawnIdx, elapsed: S.elapsed, startMoney: S.startMoney,
        lostLimit: S.lostLimit, rush: S.rush, rushT: S.rushT, rushDone: S.rushDone, lastRush: S.lastRush,
        trainSeq: S.trainSeq, firstPay: S.firstPay || 0, relaxAnnounced: S.relaxAnnounced || 0,
        capT: S.capT || 0, best: S.best || 0, directed: S.directed, stars: S.stars || 0
      },
      tiles: tiles,
      stations: S.stations.map((s) => [
        s.type, s.x, s.y, s.name, s.cap, Math.round(s.t * 100) / 100, s.lost || 0,
        Math.round((s.hot || 0) * 100) / 100, Math.round((s.fullT || 0) * 100) / 100,
        Math.round((s.cycle || 0) * 100) / 100, s.out.map(cargoOut), s.inbound
      ]),
      trains: S.trains.map((t) => [
        t.id, t.num, t.x, t.y, t.tx, t.ty, t.state, t.wait, (t.path || []).slice(), t.node, t.prog,
        t.dir, t.facing, t.cargo.map(cargoOut), t.target, t.waitDest == null ? -1 : t.waitDest,
        t.hold ? 1 : 0, t.alert || 0, t.distance || 0, t.express ? 1 : 0, t.extraCap || 0,
        t.swT == null ? -1 : t.swT
      ])
    };
  }

  function runDef(snap) {
    if (snap.mode === "endless") return RC.ENDLESS;
    if (snap.mode === "daily") return RC.dailyStage(snap.dayKey);
    const base = RC.STAGES[snap.stageIndex] || RC.STAGES[0];
    return snap.master ? RC.masterDef(base) : base;
  }
  function runOpts(snap) {
    const o = snap.opts || {};
    return {
      mode: snap.mode, stageIndex: snap.stageIndex || 0, seed: snap.seed || 1, master: !!snap.master,
      rateMul: o.rateMul, payMul: o.payMul, speedMul: o.speedMul, tutorial: false
    };
  }

  function restore(snap) {
    const def = runDef(snap), opts = runOpts(snap);
    init(def, opts);
    const st = snap.state || {};
    (snap.tiles || []).forEach((row, i) => {
      const t = S.tiles[i];
      if (!t || !row) return;
      t.dirs = row[0] | 0; t.pref = row[1] || null; t.st = row[2] < 0 ? null : row[2];
      if (row[3]) t.terr = row[3];
    });
    S.stations = (snap.stations || []).map((a, i) => ({
      id: i, type: a[0], x: a[1], y: a[2], tile: idx(a[1], a[2]), name: a[3], cap: a[4], t: a[5],
      out: (a[10] || []).map(cargoIn), bounce: 0, glow: 0, lost: a[6] || 0, hot: a[7] || 0,
      fullT: a[8] || 0, cycle: a[9] || 0, inbound: Object.assign({}, a[11] || {})
    }));
    S.trains = (snap.trains || []).map((a) => ({
      id: a[0], num: a[1], x: a[2], y: a[3], tx: a[4], ty: a[5], state: a[6], wait: a[7],
      path: (a[8] || []).slice(), node: a[9] || 0, prog: a[10] || 0, dir: a[11] || [1, 0], facing: a[12] || "e",
      cargo: (a[13] || []).map(cargoIn), target: a[14] == null ? -1 : a[14], waitDest: a[15] < 0 ? null : a[15],
      hold: !!a[16], alert: a[17] || 0, distance: a[18] || 0, express: !!a[19], extraCap: a[20] || 0,
      swT: a[21] < 0 ? null : a[21], smokeT: 0.4, chuffT: 0, loadT: 0, showInfo: 0
    }));
    const keys = ["money", "delivered", "lost", "time", "limit", "combo", "comboT", "comboMul",
      "wagonLv", "capacity", "trainCost", "wagonCost", "cap", "spawnT", "spawnIdx", "elapsed",
      "startMoney", "lostLimit", "rushT", "rushDone", "trainSeq", "firstPay", "capT", "best"];
    keys.forEach((k) => { if (typeof st[k] === "number" && isFinite(st[k])) S[k] = st[k]; });
    S.stats = Object.assign({ rails: 0, trains: 0, wagons: 0, earned: 0, spent: 0, deliveries: 0 }, st.stats || {});
    S.rush = st.rush || null;
    S.lastRush = st.lastRush || null;
    S.relaxAnnounced = st.relaxAnnounced || 0;
    S.directed = st.directed;
    S.stars = st.stars || 0;
    S.status = "play"; S.paused = false; S.speed = 1; S.drag = null;
    S.selectedStation = -1; S.selectedTrain = -1;
    S.intro = 0; S.tutorial = false; S.tutorialTo = null; S.tool = "build";
    // 저장 시점과 같은 난수 흐름에서 다시 출발합니다
    seedRnd = RC.rngFor(((S.seed ^ (Math.floor(S.elapsed * 10) & 0xffff)) >>> 0) || 1);
    RC.R.buildStatic(S);
    return S;
  }

  function summary() {
    return {
      status: S.status, stars: S.stars || 0, delivered: S.delivered, lost: S.lost,
      money: Math.round(S.money), time: Math.round(S.time), left: Math.max(0, Math.round(S.limit - S.time)), lostLimit: S.lostLimit,
      goal: S.def ? S.def.goal : 0, trains: S.trains.length, capacity: S.capacity,
      stations: S.stations.length, comboMul: S.comboMul, combo: S.combo,
      mode: S.mode, dayKey: S.dayKey, stats: S.stats, master: S.master,
      rush: S.rush ? { st: S.rush.st, kind: S.rush.kind, need: S.rush.need, got: S.rush.got, left: Math.max(0, S.rush.left) } : null,
      rushDone: S.rushDone
    };
  }

  RC.G = {
    S, start, init, update, summary, stationInfo, capCost, upgradeStation, cancelDrag, idx, inb, bfs, distMap, neighbors,
    tileAt, startDrag, extendDrag, endDrag, tapTile, buyTrain, buyWagon, setTool, setSpeed, togglePause,
    addStation, connectedStations, stationPairsConnected, trainAt, junctionDirs, dirName, cycleJunction,
    snapshot, restore, runDef, runOpts,
    upgradeExpress, upgradeTrainWagon, trainInfo, findTrain, trainCap,
    setToast: (fn) => { toastFn = fn; }, setSfx: (fn) => { sfx = fn; },
    get tileList() { return S.tiles; }
  };
})(window.RC);

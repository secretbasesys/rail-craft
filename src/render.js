/* 레일 크래프트 — 렌더러 (픽셀 지형·선로·역·기차·연출) */
window.RC = window.RC || {};
(function (RC) {
  "use strict";
  const B = 32;
  const IMG = {};
  let cv = null, ctx = null, dpr = 1, cssW = 0, cssH = 0;
  let land = null, lctx = null, water = [null, null], wctx = [], rail = null, rctx = null;
  let view = { z: 32, ox: 0, oy: 0, s: 1 };
  let state = null, biome = "plain";
  const particles = [];
  let time = 0;
  // 스테이지 소개 카드가 떠 있는 동안 그 아래(카드 사각형)에는 캔버스 글자·배지를 그리지 않습니다.
  // 반쯤 가려진 라벨이 '겹침 버그'로 보이던 문제를 막습니다.
  let blockRect = null;

  function setBlockRect(r) { blockRect = r || null; }
  function overlayBlocked() { return !!blockRect; }
  function inBlock(x, y, w, h) {
    if (!blockRect) return false;
    return x < blockRect.r && x + w > blockRect.l && y < blockRect.b && y + h > blockRect.t;
  }
  // 검증용 — 이번 프레임에 실제로 그린 라벨의 사각형
  let dbgLabels = false;
  function setDebugLabels(v) { dbgLabels = !!v; RC.R.debugLabels = []; }
  function mark(kind, x, y, w, h) { if (dbgLabels) RC.R.debugLabels.push({ kind, x: Math.round(x), y: Math.round(y), w: Math.round(w), h: Math.round(h) }); }

  function load(cb) {
    const names = Object.keys(window.RC_ASSETS || {});
    let left = names.length;
    if (!left) { cb(); return; }
    names.forEach((n) => {
      const im = new Image();
      im.onload = im.onerror = () => { if (--left <= 0) cb(); };
      im.src = window.RC_ASSETS[n];
      IMG[n] = im;
    });
  }

  function img(n) { return IMG[n]; }

  function setup(canvas) {
    cv = canvas; ctx = cv.getContext("2d");
    resize();
    window.addEventListener("resize", resize);
    if (window.visualViewport) window.visualViewport.addEventListener("resize", resize);
  }

  function resize() {
    if (!cv) return;
    dpr = Math.min(2.5, window.devicePixelRatio || 1);
    cssW = cv.clientWidth || window.innerWidth;
    cssH = cv.clientHeight || window.innerHeight;
    cv.width = Math.round(cssW * dpr);
    cv.height = Math.round(cssH * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.imageSmoothingEnabled = false;
    layout();
    if (state) buildStatic(state);
  }

  function usableWNow() {
    const pe = document.getElementById("panel");
    const p = pe && !pe.classList.contains("hidden") && document.body.classList.contains("desktop") ? pe.getBoundingClientRect().width + 14 : 0;
    return cssW - p;
  }

  function layout() {
    const panelEl = document.getElementById("panel");
    const hudEl = document.getElementById("hud");
    const barEl = document.getElementById("bottomBar");
    const boardEl = document.getElementById("stationBoard");
    const panel = panelEl && !panelEl.classList.contains("hidden") && document.body.classList.contains("desktop")
      ? panelEl.getBoundingClientRect().width + 14 : 0;
    let top = hudEl && !hudEl.classList.contains("hidden") ? hudEl.getBoundingClientRect().bottom + 4 : 4;
    let bottom = 8;
    if (barEl && !barEl.classList.contains("hidden")) bottom = cssH - barEl.getBoundingClientRect().top + 6;
    if (boardEl && !boardEl.classList.contains("hidden") && !document.body.classList.contains("desktop")) {
      bottom = cssH - boardEl.getBoundingClientRect().top + 6;
    }
    const aw = cssW - panel, ah = Math.max(180, cssH - top - bottom);
    let z = 32;
    if (Math.min(aw / RC.W, ah / RC.H) >= 62) z = 64;
    else if (usableWNow() < RC.W * 32 + 6) z = Math.floor((usableWNow() - 4) / RC.W);
    const mw = RC.W * z, mh = RC.H * z;
    const usableW = cssW - panel;
    const desk = document.body.classList.contains("desktop");
    const boardH = boardEl && !desk && !boardEl.classList.contains("hidden") ? boardEl.getBoundingClientRect().height : 0;
    const stripEl = document.getElementById("trainStrip");
    const stripH = stripEl && !desk && !stripEl.classList.contains("hidden") ? 40 : 0;
    const goalEl = document.getElementById("goalBar");
    const goalH = goalEl && !desk && !goalEl.classList.contains("hidden") ? 30 : 0;
    const groupH = mh + (boardH ? goalH + boardH + stripH + 12 : 0);
    const oyRaw = top + Math.max(0, (ah - groupH) * 0.5);
    view = { z, s: z / B, ox: Math.max(4, Math.round((usableW - mw) / 2)), oy: Math.round(oyRaw), mw, mh };
    if (boardEl && !desk) {
      if (goalEl && !goalEl.classList.contains("hidden")) { goalEl.style.top = Math.round(oyRaw + mh + 6) + "px"; goalEl.style.bottom = "auto"; }
      const bt = Math.round(oyRaw + mh + 6 + goalH + 2);
      if (!boardEl.classList.contains("hidden")) { boardEl.style.top = bt + "px"; boardEl.style.bottom = "auto"; }
      if (stripEl && !stripEl.classList.contains("hidden")) { stripEl.style.top = (bt + boardH + 2) + "px"; stripEl.style.bottom = "auto"; }
    }
    if (state) applyView();
  }

  function applyView() {}

  function buildStatic(st) {
    state = st; biome = st.def.biome;
    const mw = RC.W * B, mh = RC.H * B;
    land = document.createElement("canvas"); land.width = mw; land.height = mh; lctx = land.getContext("2d");
    lctx.imageSmoothingEnabled = false;
    water = []; wctx = [];
    for (let f = 0; f < 2; f++) {
      const c = document.createElement("canvas"); c.width = mw; c.height = mh; water.push(c); wctx.push(c.getContext("2d"));
    }
    const rnd = RC.rngFor(st.seed || 1234567);
    st.tiles.forEach((t) => {
      const base = "t_" + biome + "_";
      let key;
      if (t.terr === "water") { key = "water" + (f0(t) + 1); }
      else if (t.terr === "rock") key = "rock" + (t.v === 1 ? "2" : "");
      else if (t.terr === "forest") key = t.v === 1 ? "forest2" : "forest";
      else key = "grass" + (t.v + 1);
      const x = t.x * B, y = t.y * B;
      if (t.terr === "water") {
        for (let f = 0; f < 2; f++) {
          const im = img("t_" + biome + "_water" + (f + 1 + ((t.v % 2))) ) || img("t_" + biome + "_water" + (f + 1));
          wctx[f].drawImage(im, x, y);
        }
      } else {
        const im = img(base + key) || img("t_" + biome + "_grass1");
        lctx.drawImage(im, x, y);
        // 풀밭에 작은 덤불·꽃 장식 (타일 반복감 완화)
        if (t.terr === "grass" && t.st == null) {
          const h = (t.x * 31 + t.y * 57) % 17;
          if (h === 3) lctx.drawImage(img(base + "bush"), x, y);
          if (h === 9) {
            const c = ["#fff3b0", "#ffd166", "#f7a8c4"][(t.x + t.y) % 3];
            lctx.fillStyle = c; lctx.fillRect(x + 8, y + 20, 1, 1); lctx.fillRect(x + 9, y + 19, 1, 1);
            lctx.fillRect(x + 22, y + 9, 1, 1); lctx.fillRect(x + 23, y + 10, 1, 1);
          }
        }
      }
    });
    buildRails(st);
  }

  function f0(t) { return (t.x * 3 + t.y * 5) % 2; }

  function invalidate() { if (state) buildRails(state); }

  function buildRails(st) {
    const mw = RC.W * B, mh = RC.H * B;
    if (!rail) { rail = document.createElement("canvas"); rail.width = mw; rail.height = mh; rctx = rail.getContext("2d"); }
    rctx.clearRect(0, 0, mw, mh);
    rctx.imageSmoothingEnabled = false;
    st.tiles.forEach((t) => {
      if (!t.dirs) return;
      drawRailTile(rctx, t, st);
    });
  }

  function px(x, y, col) { rctx.fillStyle = col; rctx.fillRect(Math.round(x), Math.round(y), 1, 1); }

  function line(x0, y0, x1, y1, col, w) {
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    const dx = Math.abs(x1 - x0), dy = Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let err = dx - dy;
    rctx.fillStyle = col;
    for (;;) {
      rctx.fillRect(x0, y0, w || 1, w || 1);
      if (x0 === x1 && y0 === y1) break;
      const e2 = 2 * err;
      if (e2 > -dy) { err -= dy; x0 += sx; }
      if (e2 < dx) { err += dx; y0 += sy; }
    }
  }

  // 선로 한 타일 — 자갈·침목·레일
  function drawRailTile(c, t, st) {
    const cx = t.x * B + B / 2, cy = t.y * B + B / 2;
    const bridge = t.terr === "water", tunnel = t.terr === "rock";
    const segs = [];
    for (let i = 0; i < 8; i++) {
      const bit = RC.ADJ[i][2];
      if (!(t.dirs & bit)) continue;
      const dx = RC.ADJ[i][0], dy = RC.ADJ[i][1];
      const L = (dx && dy) ? Math.SQRT1_2 : 1;
      segs.push({ dx, dy, nx: -dy * L, ny: dx * L, ex: cx + dx * 16, ey: cy + dy * 16 });
    }
    const isJ = segs.length >= 3;
    const rr = RC.rngFor(t.x * 131 + t.y * 17 + 5);

    if (bridge) {
      // 다리 상판 — 판자와 난간
      segs.forEach((s) => {
        for (let k = -8; k <= 8; k++) {
          const col = k === 0 ? "#7a5636" : (k % 4 === 0 ? "#8a6440" : (k % 2 === 0 ? "#a87a4e" : "#b98a5c"));
          line(cx + s.nx * k, cy + s.ny * k, s.ex + s.nx * k, s.ey + s.ny * k, col, 1);
        }
        // 난간
        line(cx + s.nx * 9, cy + s.ny * 9, s.ex + s.nx * 9, s.ey + s.ny * 9, "#5a3f28", 1);
        line(cx - s.nx * 9, cy - s.ny * 9, s.ex - s.nx * 9, s.ey - s.ny * 9, "#5a3f28", 1);
        for (let j = 3; j < 16; j += 5) {
          line(cx + s.dx * j - s.nx * 9, cy + s.dy * j - s.ny * 9, cx + s.dx * j + s.nx * 9, cy + s.dy * j + s.ny * 9, "#6b4a2e", 1);
        }
      });
    } else {
      // 자갈 깔판 — 폭 12px, 가장자리 어둡게
      segs.forEach((s) => {
        for (let k = -5; k <= 5; k++) {
          let col = "#7c5f3f";
          if (Math.abs(k) >= 4) col = "#5c4530";
          else if ((k + 5) % 3 === 0) col = "#8d6d47";
          line(cx + s.nx * k, cy + s.ny * k, s.ex + s.nx * k, s.ey + s.ny * k, col, 1);
        }
        // 자갈 알갱이
        for (let j = 2; j < 15; j += 2) {
          const side = rr() < 0.5 ? -1 : 1;
          const k = side * (1 + Math.floor(rr() * 4));
          px(cx + s.dx * j + s.nx * k, cy + s.dy * j + s.ny * k, rr() < 0.5 ? "#a8875a" : "#5d452c");
        }
        if (tunnel) {
          for (const off of [-7, 7]) {
            line(cx + s.nx * off, cy + s.ny * off, s.ex + s.nx * off, s.ey + s.ny * off, "#565660", 2);
            line(cx + s.nx * (off - 1), cy + s.ny * (off - 1), s.ex + s.nx * (off - 1), s.ey + s.ny * (off - 1), "#8d8d97", 1);
          }
        }
      });
    }
    // 침목 — 3px 두께, 5px 간격
    segs.forEach((s) => {
      for (let j = 3; j < 16; j += 5) {
        const x0 = cx + s.dx * j - s.nx * 4.6, y0 = cy + s.dy * j - s.ny * 4.6;
        const x1 = cx + s.dx * j + s.nx * 4.6, y1 = cy + s.dy * j + s.ny * 4.6;
        line(x0, y0, x1, y1, "#3f2e1c", 2);
        line(x0, y0, x1, y1, "#9a7448", 1);
      }
    });
    // 레일 두 줄 — 어두운 밑 + 밝은 윗면
    segs.forEach((s) => {
      for (const off of [-2.6, 2.6]) {
        line(cx + s.nx * off, cy + s.ny * off, s.ex + s.nx * off, s.ey + s.ny * off, "#565d64", 2);
        line(cx + s.nx * off, cy + s.ny * off, s.ex + s.nx * off, s.ey + s.ny * off, "#c6d0d8", 1);
      }
    });
    // 중심 조인트
    rctx.fillStyle = "#8a6c48";
    rctx.fillRect(cx - 2, cy - 2, 4, 4);
    // 분기점 표식
    if (isJ) {
      rctx.fillStyle = "#3a2a1e"; rctx.fillRect(cx - 3, cy - 3, 7, 7);
      rctx.fillStyle = "#c99a4c"; rctx.fillRect(cx - 2, cy - 2, 5, 5);
      rctx.fillStyle = "#fbe3a0"; rctx.fillRect(cx - 1, cy - 1, 2, 2);
      if (t.pref) {
        const [dx, dy] = RC.dirVec(t.pref);
        line(cx, cy, cx + dx * 7, cy + dy * 7, "#3a2a1e", 2);
        line(cx, cy, cx + dx * 6, cy + dy * 6, "#ffe6a0", 1);
      }
    }
  }

  // ── 좌표 ───────────────────────────────────────────────
  function sx(tx) { return view.ox + tx * view.z; }
  function sy(ty) { return view.oy + ty * view.z; }
  function scale() { return view.z / B; }

  function draw(dt) {
    if (!ctx || !state) return;
    if (dbgLabels) RC.R.debugLabels.length = 0;
    time += dt;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.imageSmoothingEnabled = false;
    // 배경 — 크림색 보드
    const g = ctx.createLinearGradient(0, 0, 0, cssH);
    g.addColorStop(0, "#f6efdc"); g.addColorStop(1, "#e9dfc4");
    ctx.fillStyle = g; ctx.fillRect(0, 0, cssW, cssH);
    drawBackdrop();
    // 보드 그림자 + 테두리
    const { ox, oy, mw, mh } = view;
    ctx.save();
    ctx.shadowColor = "rgba(72,54,32,.28)"; ctx.shadowBlur = 22; ctx.shadowOffsetY = 8;
    ctx.fillStyle = "#2f6b4f"; ctx.fillRect(ox - 4, oy - 4, mw + 8, mh + 8);
    ctx.restore();
    ctx.fillStyle = "#3a2a1e"; ctx.fillRect(ox - 3, oy - 3, mw + 6, mh + 6);
    // 지형
    ctx.drawImage(land, ox, oy, mw, mh);
    const f = Math.floor(time * 2.4) % 2;
    ctx.drawImage(water[f], ox, oy, mw, mh);
    drawGrid();
    // 선로
    ctx.drawImage(rail, ox, oy, mw, mh);
    // 역 건물
    state.stations.forEach((s) => drawStation(s, dt));
    drawJunctions();
    // 첫 안내 — 금빛 점선
    if (state.tutorial && state.stations.length > 1) drawGuide();
    // 미리보기
    if (state.drag) drawPreview(state.drag);
    // 열차
    state.trains.forEach((tr) => drawTrain(tr, dt));
    // 역 이름표 (열차·선로 위)
    state.stations.forEach((s) => drawStationLabel(s));
    drawRush();
    // 파티클 — 보드 안쪽만 그립니다 (연기가 HUD를 덮지 않게)
    updateParticles(dt);
    ctx.save();
    ctx.beginPath();
    ctx.rect(ox, oy, mw, mh);
    ctx.clip();
    drawParticles();
    ctx.restore();
    // 구름 그림자
    drawCloudShadows();
  }

  function drawGuide() {
    const a = state.stations[0], b = state.tutorialTo;
    if (!a || !b) return;
    const x0 = sx(a.x + 0.5), y0 = sy(a.y + 0.5), x1 = sx(b.x + 0.5), y1 = sy(b.y + 0.5);
    ctx.save();
    ctx.setLineDash([7, 6]);
    ctx.lineDashOffset = -(time * 26) % 26;
    ctx.strokeStyle = "rgba(255,214,94,.95)";
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    ctx.setLineDash([]);
    const ang = Math.atan2(y1 - y0, x1 - x0);
    ctx.fillStyle = "#ffd65e";
    ctx.beginPath();
    ctx.moveTo(x1 - Math.cos(ang) * 14, y1 - Math.sin(ang) * 14);
    ctx.lineTo(x1 - Math.cos(ang) * 14 - Math.sin(ang) * 7, y1 - Math.sin(ang) * 14 + Math.cos(ang) * 7);
    ctx.lineTo(x1 - Math.cos(ang) * 14 + Math.sin(ang) * 7, y1 - Math.sin(ang) * 14 - Math.cos(ang) * 7);
    ctx.closePath(); ctx.fill();
    ctx.restore();
  }

  function drawGrid() {
    const v = view;
    const strong = (state && (state.drag || state.tool === "remove"));
    ctx.save();
    if (strong) {
      ctx.fillStyle = "rgba(192,57,43,.045)";
      ctx.fillRect(v.ox, v.oy, v.mw, v.mh);
    }
    ctx.strokeStyle = "rgba(58,42,30," + (strong ? 0.28 : 0.06) + ")";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 0; i <= RC.W; i++) {
      const x = Math.round(v.ox + i * v.z) + 0.5;
      ctx.moveTo(x, v.oy); ctx.lineTo(x, v.oy + v.mh);
    }
    for (let j = 0; j <= RC.H; j++) {
      const y = Math.round(v.oy + j * v.z) + 0.5;
      ctx.moveTo(v.ox, y); ctx.lineTo(v.ox + v.mw, y);
    }
    ctx.stroke();
    ctx.restore();
  }

  function drawBackdrop() {
    // 종이 결 점선
    ctx.fillStyle = "rgba(120,96,60,.06)";
    for (let y = 14; y < cssH; y += 26) for (let x = 14; x < cssW; x += 26) ctx.fillRect(x, y, 2, 2);
    // 보드 밖에는 아무것도 그리지 않습니다 (지도 클리핑)
  }

  function drawCloudShadows() {
    const k = (time * 6) % (cssW + 240) - 120;
    ctx.save();
    ctx.globalAlpha = 0.06;
    ctx.fillStyle = "#2b5a44";
    ctx.beginPath();
    ctx.ellipse(view.ox + k * 0.6 % (view.mw + 200) - 60, view.oy + view.mh * 0.25, 70, 26, 0, 0, 7);
    ctx.ellipse(view.ox + (k * 0.4 + 300) % (view.mw + 200) - 60, view.oy + view.mh * 0.7, 54, 20, 0, 0, 7);
    ctx.fill();
    ctx.restore();
  }

  const SC = () => view.z / B;

  function drawJunctions() {
    const sc = SC();
    state.tiles.forEach((t) => {
      if (!t.dirs) return;
      let n = 0;
      for (let i = 0; i < 8; i++) if (t.dirs & RC.ADJ[i][2]) n++;
      if (n < 3) return;
      if (t.st != null) return; // 역 위 분기는 이름표 배지로 표시
      const cx = sx(t.x + 0.5), cy = sy(t.y + 0.5);
      const pulse = t.pref ? (0.5 + 0.5 * Math.sin(time * 4)) : 0;
      ctx.globalAlpha = 0.9;
      ctx.fillStyle = "#3a2a1e";
      ctx.beginPath(); ctx.arc(cx, cy, 5.2 * sc, 0, 7); ctx.fill();
      ctx.fillStyle = t.pref ? "#ffd96a" : "#c9a55a";
      ctx.beginPath(); ctx.arc(cx, cy, 3.6 * sc, 0, 7); ctx.fill();
      if (t.pref) {
        const [dx, dy] = RC.dirVec(t.pref);
        ctx.strokeStyle = "#3a2a1e"; ctx.lineWidth = 2 * sc;
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + dx * 9 * sc, cy + dy * 9 * sc); ctx.stroke();
        ctx.strokeStyle = "#fff0b8"; ctx.lineWidth = 1 * sc;
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + dx * 8 * sc, cy + dy * 8 * sc); ctx.stroke();
        // 화살촉
        const ax = cx + dx * 9 * sc, ay = cy + dy * 9 * sc;
        const nx2 = -dy, ny2 = dx;
        ctx.fillStyle = "#3a2a1e";
        ctx.beginPath();
        ctx.moveTo(ax + dx * 3 * sc, ay + dy * 3 * sc);
        ctx.lineTo(ax - dx * 1 * sc + nx2 * 3 * sc, ay - dy * 1 * sc + ny2 * 3 * sc);
        ctx.lineTo(ax - dx * 1 * sc - nx2 * 3 * sc, ay - dy * 1 * sc - ny2 * 3 * sc);
        ctx.closePath(); ctx.fill();
        ctx.globalAlpha = 0.35 + pulse * 0.4;
        ctx.strokeStyle = "#ffe6a0"; ctx.lineWidth = 1.5 * sc;
        ctx.beginPath(); ctx.arc(cx, cy, (7 + pulse * 3) * sc, 0, 7); ctx.stroke();
      }
      ctx.globalAlpha = 1;
    });
  }

  function drawStation(s, dt) {
    const z = view.z, sc = SC();
    const cx = sx(s.x + 0.5), cy = sy(s.y + 0.5);
    const im = img("st_" + s.type);
    if (!im) return;
    const w = 58 * sc, h = 50 * sc;
    const bob = s.bounce > 0 ? Math.sin((1 - s.bounce / 0.35) * Math.PI) * 3 : 0;
    // 화면(보드) 안으로 건물 위치를 밀어 넣습니다 — 가장자리 역이 잘리지 않게
    const v = view;
    let bx = cx - w / 2, by = cy + 14 * sc - h - bob;
    if (bx < v.ox + 2) bx = v.ox + 2;
    if (bx + w > v.ox + v.mw - 2) bx = v.ox + v.mw - 2 - w;
    if (by < v.oy + 2) by = v.oy + 2;
    // 그림자
    ctx.globalAlpha = 0.18; ctx.fillStyle = "#2b1c10";
    ctx.beginPath(); ctx.ellipse(cx, cy + 15 * sc, 25 * sc, 7 * sc, 0, 0, 7); ctx.fill();
    ctx.globalAlpha = 1;
    ctx.drawImage(im, Math.round(bx), Math.round(by), Math.round(w), Math.round(h));
    // 가공역 — 화로·굴뚝 연기·가공 게이지
    const needs = RC.STATION[s.type].needs;
    if (needs.length && state.tiles[s.tile].dirs) drawProcessing(s, bx, by, w, h, dt);
    // 수요 아이콘 리본 (건물 위) + 가공 진행 게이지
    const needs2 = RC.STATION[s.type].needs;
    if (needs2.length) {
      const n = needs.length, iw = 11 * sc, gap = 2 * sc;
      const rw = n * (iw + gap) + 5 * sc;
      const rx = Math.max(v.ox + 2, Math.min(v.ox + v.mw - rw - 2, cx - rw / 2));
      const ry = Math.max(v.oy + 2, by - 16 * sc);
      const rh = 15 * sc;
      ctx.fillStyle = "rgba(70,48,30,.9)";
      roundRect(rx, ry, rw, rh, 3 * sc); ctx.fill();
      needs.forEach((k, i) => {
        const ic = img("cargo_" + k);
        if (ic) ctx.drawImage(ic, rx + 2.5 * sc + i * (iw + gap), ry + 1.2 * sc, iw, iw);
      });
      if (state.tiles[s.tile].dirs) {
        const cyc = s.cycle || (state.def.rate * state.rateMul) || 3;
        const p = Math.min(1, Math.max(0, 1 - s.t / cyc));
        const hot = (s.hot || 0) > 0;
        ctx.fillStyle = "rgba(0,0,0,.35)";
        ctx.fillRect(rx + 1.5 * sc, ry + rh - 3.4 * sc, rw - 3 * sc, 2.2 * sc);
        ctx.fillStyle = s.type === "iron" ? (hot ? "#ffd27a" : "#f0a24a") : (hot ? "#b6f4ee" : "#4fb9ae");
        ctx.fillRect(rx + 1.5 * sc, ry + rh - 3.4 * sc, (rw - 3 * sc) * p, 2.2 * sc);
      }
    }
    // 대기 화물
    const out = s.out;
    if (out.length) {
      const iw = 13 * sc;
      const x0 = cx + 17 * sc, y0 = cy + 1 * sc;
      const c = img("cargo_" + out[0].kind);
      if (c) {
        ctx.fillStyle = "rgba(58,42,30,.55)";
        roundRect(x0 - 1.5 * sc, y0 - 1.5 * sc, iw + 3 * sc + 9 * sc, iw + 3 * sc, 3 * sc); ctx.fill();
        ctx.drawImage(c, Math.round(x0), Math.round(y0), iw, iw);
      }
      const n = out.length;
      const bx = x0 + iw + 0.5 * sc, by = y0 + iw - 4 * sc;
      ctx.fillStyle = n >= s.cap ? "#c0392b" : "#3a2a1e";
      ctx.beginPath(); ctx.arc(bx + 5 * sc, by + 3 * sc, 6 * sc, 0, 7); ctx.fill();
      ctx.fillStyle = "#fff6e2";
      ctx.font = `bold ${Math.round(8.5 * Math.max(1, sc * 0.9))}px Galmuri11, sans-serif`;
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(String(n), bx + 5 * sc, by + 3.4 * sc);
      if (s.cap - out.length <= 1) {
        const t = Math.sin(time * 7) * 0.5 + 0.5;
        const g2 = ctx.createRadialGradient(cx, cy + 2 * sc, 2, cx, cy + 2 * sc, 30 * sc);
        g2.addColorStop(0, "rgba(224,74,58," + (0.22 + t * 0.18) + ")");
        g2.addColorStop(1, "rgba(224,74,58,0)");
        ctx.fillStyle = g2;
        ctx.beginPath(); ctx.arc(cx, cy + 2 * sc, 30 * sc, 0, 7); ctx.fill();
      }
    }
    if (s.glow > 0) {
      const gg = ctx.createRadialGradient(cx, cy, 4, cx, cy, (34 + (1 - s.glow) * 26) * sc);
      gg.addColorStop(0, "rgba(255,214,94," + (s.glow * 0.35) + ")");
      gg.addColorStop(1, "rgba(255,214,94,0)");
      ctx.fillStyle = gg;
      ctx.beginPath(); ctx.arc(cx, cy, (34 + (1 - s.glow) * 26) * sc, 0, 7); ctx.fill();
      s.glow = Math.max(0, s.glow - 0.02);
    }
    if (s.bounce > 0) s.bounce = Math.max(0, s.bounce - 0.016);
  }

  // 가공역 연출 — 화로 불빛 · 굴뚝 연기 · 가공 게이지
  function drawProcessing(s, bx, by, w, h, dt) {
    const sc = SC();
    const hot = (s.hot || 0) > 0;
    // 화로 창 — 제철소는 항상 은은하게, 원료를 받으면 활활
    if (s.type === "iron") {
      const fx = bx + w * 0.5, fy = by + h * 0.8;
      const fl = 0.55 + 0.25 * Math.sin(time * 9) + (hot ? 0.3 : 0);
      const g = ctx.createRadialGradient(fx, fy, 1, fx, fy, (hot ? 15 : 9) * sc);
      g.addColorStop(0, "rgba(255,214,120," + Math.min(1, fl) + ")");
      g.addColorStop(0.5, "rgba(255,138,52," + (0.5 * Math.min(1, fl)) + ")");
      g.addColorStop(1, "rgba(255,120,40,0)");
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(fx, fy, (hot ? 16 : 10) * sc, 0, 7); ctx.fill();
      // 굴뚝 연기 — 두 굴뚝
      s.smokeAcc = (s.smokeAcc || 0) + dt;
      if (s.smokeAcc > (hot ? 0.22 : 0.62)) {
        s.smokeAcc = 0;
        chimney(bx + w * 0.37, by + h * 0.06, sc, hot);
        chimney(bx + w * 0.57, by + h * 0.08, sc, hot);
      }
      if (hot && Math.random() < 0.2) {
        const ex = (bx + w * 0.5 - view.ox) / view.z, ey = (by + h * 0.28 - view.oy) / view.z;
        add({ type: "puff", x: ex, y: ey, vx: (Math.random() - 0.5) * 10, vy: -26 - Math.random() * 14, life: 0.7, max: 0.7, size: 1.4, col: "#ffb060", ember: true });
      }
    }
    // 항구 — 강철을 받으면 수증기가 피어오릅니다
    if (s.type === "port") {
      s.steamAcc = (s.steamAcc || 0) + dt;
      if (s.steamAcc > (hot ? 0.34 : 0.9)) {
        s.steamAcc = 0;
        add({
          type: "puff", x: (bx + w * 0.24 - view.ox) / view.z, y: (by + h * 0.42 - view.oy) / view.z,
          vx: (Math.random() - 0.5) * 6, vy: -18 - Math.random() * 10,
          life: 1.3, max: 1.3, size: (hot ? 2.6 : 1.9) + Math.random(), col: "#f2fbff"
        });
      }
    }
    // 가공 게이지는 수요 리본 아래줄에 그립니다 (이름표와 겹치지 않게)
  }

  function chimney(bx, by, sc, hot) {
    const wx = (bx - view.ox) / view.z, wy = (by - view.oy) / view.z;    add({
      type: "puff", x: wx, y: wy, vx: (Math.random() - 0.5) * 5 + 3, vy: -20 - Math.random() * 12,
      life: hot ? 1.5 : 1.1, max: hot ? 1.5 : 1.1,
      size: (hot ? 3.2 : 2.2) + Math.random() * 1.6,
      col: hot ? "#6b6157" : "#b8b4ac", ember: hot
    });
  }

  // 특송 배지 — 역 이름표 아래에 화물 아이콘 + 남은 시간
  function drawRush() {
    const r = state.rush;
    if (!r) return;
    const st = state.stations[r.st];
    if (!st) return;
    const sc = SC();
    const cx = sx(st.x + 0.5), cy = sy(st.y + 0.5);
    const v = view;
    const pw = 58 * sc, ph = 16 * sc;
    const bobY = Math.sin(time * 5) * 1.5 * sc;
    const px = Math.max(v.ox + 3, Math.min(v.ox + v.mw - pw - 3, cx - pw / 2));
    const py = cy + 30 * sc + bobY;
    if (inBlock(px - 2 * sc, py - 5 * sc, pw + 4 * sc, ph + 7 * sc)) return;
    mark("rush", px, py, pw, ph);
    ctx.fillStyle = "rgba(58,42,30,.92)";
    roundRect(px, py, pw, ph, 4 * sc); ctx.fill();
    ctx.strokeStyle = "#ffd25e"; ctx.lineWidth = 1.5 * sc;
    roundRect(px, py, pw, ph, 4 * sc); ctx.stroke();
    const ic = img("cargo_" + r.kind);
    if (ic) ctx.drawImage(ic, Math.round(px + 3 * sc), Math.round(py + 2.5 * sc), 11 * sc, 11 * sc);
    ctx.fillStyle = "#fff3cf";
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = `bold ${Math.round(9 * sc)}px Galmuri11, sans-serif`;
    ctx.fillText(r.got + "/" + r.need, px + 17 * sc, py + ph / 2 + 0.5);
    ctx.fillStyle = "#ffd25e"; ctx.textAlign = "right";
    ctx.fillText(Math.ceil(r.left) + "s", px + pw - 3 * sc, py + ph / 2 + 0.5);
    // 남은 시간 바
    const p = Math.max(0, Math.min(1, r.left / r.dur));
    ctx.fillStyle = "rgba(0,0,0,.28)"; ctx.fillRect(px + 2 * sc, py + ph - 2.4 * sc, pw - 4 * sc, 1.6 * sc);
    ctx.fillStyle = p < 0.3 ? "#ff8a5e" : "#7fd06a";
    ctx.fillRect(px + 2 * sc, py + ph - 2.4 * sc, (pw - 4 * sc) * p, 1.6 * sc);
    // 위를 가리키는 삼각형
    ctx.fillStyle = "#ffd25e";
    ctx.beginPath();
    ctx.moveTo(cx - 4 * sc, py + 0.5 * sc); ctx.lineTo(cx + 4 * sc, py + 0.5 * sc); ctx.lineTo(cx, py - 4 * sc);
    ctx.closePath(); ctx.fill();
  }

  function roundRect(x, y, w, h, r) {
    const rr = Math.min(r, h / 2, w / 2);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr);
    ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr);
    ctx.closePath();
  }

  function drawStationLabel(s) {
    const sc = SC();
    const cx = sx(s.x + 0.5), cy = sy(s.y + 0.5);
    const v = view;
    const label = s.name;
    ctx.font = `${Math.round(10 * Math.max(1, sc * 0.9))}px Galmuri11, sans-serif`;
    ctx.textAlign = "center"; ctx.textBaseline = "top";
    const tw = ctx.measureText(label).width + 10 * sc;
    const ly = cy + 16 * sc;
    const lx = Math.max(v.ox + 3, Math.min(v.ox + v.mw - tw - 3, cx - tw / 2));
    if (inBlock(lx - 2 * sc, ly - 2 * sc, tw + 4 * sc, 32 * sc)) return;
    mark("station", lx, ly, tw, 13 * Math.max(1, sc * 0.8));
    ctx.fillStyle = "rgba(58,42,30,.86)";
    roundRect(lx, ly, tw, 13 * Math.max(1, sc * 0.8), 3 * sc); ctx.fill();
    ctx.fillStyle = "#fbf3df";
    ctx.fillText(label, lx + tw / 2, ly + 1.5 * Math.max(1, sc * 0.8));
    // 분기 배지
    const tl = state.tiles[s.tile];
    if (tl && RC.G.junctionDirs(tl).length >= 3) {
      const txt = "분기 · " + (tl.pref ? RC.G.dirName(tl.pref) : "자동");
      ctx.font = `bold ${Math.round(9 * sc)}px Galmuri11, sans-serif`;
      const bw = ctx.measureText(txt).width + 8 * sc;
      const bx2 = Math.max(v.ox + 3, Math.min(v.ox + v.mw - bw - 3, cx - bw / 2));
      ctx.fillStyle = "rgba(120,86,40,.95)";
      roundRect(bx2, ly + 15 * Math.max(1, sc * 0.8), bw, 12 * sc, 3 * sc); ctx.fill();
      ctx.fillStyle = "#ffe6a0"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(txt, bx2 + bw / 2, ly + 15 * Math.max(1, sc * 0.8) + 6 * sc);
    }
    // 적체 임박 배지
    if (s.out.length >= s.cap - 1 && s.out.length > 0) {
      const bx = lx + tw + 2 * sc, byy = ly - 1 * sc;
      ctx.fillStyle = "#c0392b"; ctx.beginPath(); ctx.arc(bx + 6 * sc, byy + 6 * sc, 6.5 * sc, 0, 7); ctx.fill();
      ctx.fillStyle = "#fff6e2"; ctx.font = `bold ${Math.round(9 * sc)}px Galmuri11`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText("!", bx + 6 * sc, byy + 6.5 * sc);
    }
  }

  function drawTrain(tr, dt) {
    const z = view.z, sc = SC();
    let park = 0;
    if (tr.state === "idle" || tr.state === "load" || tr.state === "deliver") {
      const mates = state.trains.filter((o) => Math.abs(o.x - tr.x) < 0.6 && Math.abs(o.y - tr.y) < 0.6);
      park = mates.indexOf(tr);
      if (park < 0) park = 0;
    }
    const cx = sx(tr.x) + (park ? (park % 2 ? 1 : -1) * Math.ceil(park / 2) * 9 * sc : 0) + (park > 0 ? 4 * sc : 0);
    const cy = sy(tr.y) - (park > 2 ? 8 * sc : 0);
    const dir = tr.facing || "e";
    const key = (tr.express ? "loco_x_" : "loco_") + dir;
    const im = img(key), wag = img("wagon_" + (tr.cargo.length ? tr.cargo[0].kind : "empty") + "_" + dir);
    const w = 34 * sc, h = 20 * sc;
    // 그림자
    ctx.globalAlpha = 0.2; ctx.fillStyle = "#241608";
    ctx.beginPath(); ctx.ellipse(cx, cy + h * 0.42, w * 0.38, h * 0.22, 0, 0, 7); ctx.fill();
    ctx.globalAlpha = 1;
    // 화차 (뒤)
    if (wag) {
      const [bx, by] = RC.dirVec({ e: 4, w: 64, n: 1, s: 16 }[dir]);
      const wx = cx - bx * 15 * sc, wy = cy - by * 15 * sc;
      ctx.globalAlpha = 1;
      ctx.drawImage(wag, Math.round(wx - 13 * sc), Math.round(wy - 9 * sc), 26 * sc, 18 * sc);
      if (tr.cargo.length > 1) {
        const ic = img("cargo_" + tr.cargo[1].kind);
        if (ic) ctx.drawImage(ic, Math.round(wx - 4 * sc), Math.round(wy - 14 * sc), 9 * sc, 9 * sc);
      }
    }
    if (im) ctx.drawImage(im, Math.round(cx - w / 2), Math.round(cy - h / 2), Math.round(w), Math.round(h));
    // 열차 번호·색 배지 — 2대부터
    if (state.trains.length >= 2) {
      const col = RC.TRAIN_COLORS[((tr.num || 1) - 1) % RC.TRAIN_COLORS.length];
      const nx = cx + 17 * sc, ny = cy - 8 * sc;
      ctx.fillStyle = "rgba(48,32,18,.92)";
      ctx.beginPath(); ctx.arc(nx, ny, 6.4 * sc, 0, 7); ctx.fill();
      ctx.fillStyle = col;
      ctx.beginPath(); ctx.arc(nx, ny, 4.8 * sc, 0, 7); ctx.fill();
      ctx.fillStyle = "#fff8e6"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = `bold ${Math.round(7.5 * sc)}px Galmuri11, sans-serif`;
      ctx.fillText(String(tr.num), nx, ny + 0.5 * sc);
    }
    // 급행 — 황금 트림 글로우 · 속도 잔상
    if (tr.express) {
      ctx.globalAlpha = 0.22 + 0.12 * (0.5 + 0.5 * Math.sin(time * 7));
      ctx.strokeStyle = "#ffd25e"; ctx.lineWidth = 1.8 * sc;
      ctx.beginPath(); ctx.ellipse(cx, cy, w * 0.56, h * 0.62, 0, 0, 7); ctx.stroke();
      ctx.globalAlpha = 1;
      if (tr.state === "move" || tr.state === "haul") {
        tr.streakT = (tr.streakT || 0) - dt;
        if (tr.streakT <= 0) {
          tr.streakT = 0.07;
          const [vx, vy] = RC.dirVec({ e: 4, w: 64, n: 1, s: 16 }[dir]);
          add({
            type: "streak", x: tr.x - vx * 0.5 + (Math.random() - 0.5) * 0.2, y: tr.y - vy * 0.5 + (Math.random() - 0.5) * 0.24,
            vx: -vx * 2.2, vy: -vy * 2.2, life: 0.26, max: 0.26, len: 7, vertical: Math.abs(vy) > Math.abs(vx)
          });
        }
      }
    }
    // 정지/대기 표시 — 목적지 말풍선이 떠 있으면 말풍선이 '정지 ·'를 이미 쓰고 있으므로 겹치지 않게 생략
    if (tr.state === "hold" && tr.showInfo <= 0 && !inBlock(cx - 10 * sc, cy - 23 * sc, 20 * sc, 13 * sc)) {
      mark("hold", cx - 9 * sc, cy - 22 * sc, 18 * sc, 12 * sc);
      ctx.fillStyle = "rgba(58,42,30,.9)";
      roundRect(cx - 9 * sc, cy - 22 * sc, 18 * sc, 12 * sc, 3 * sc); ctx.fill();
      ctx.fillStyle = "#ffd86a"; ctx.font = `bold ${Math.round(9 * sc)}px Galmuri11, sans-serif`;
      ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText("정지", cx, cy - 16 * sc);
    }
    if (tr.alert > 0) {
      tr.alert -= dt;
      if (!inBlock(cx + 4 * sc, cy - 22 * sc, 12 * sc, 12 * sc)) {
      ctx.fillStyle = "#c0392b"; ctx.beginPath(); ctx.arc(cx + 10 * sc, cy - 16 * sc, 6 * sc, 0, 7); ctx.fill();
      ctx.fillStyle = "#fff"; ctx.font = `bold ${Math.round(9 * sc)}px Galmuri11`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText("!", cx + 10 * sc, cy - 15.5 * sc);
      }
    }
    if (tr.smokeT > 0) tr.smokeT -= dt;
    if (tr.showInfo > 0) {
      const sid = tr.cargo.length ? tr.cargo[0].dest : tr.waitDest;
      const dest = state.stations[sid];
      if (dest) {
        const txt = (tr.hold ? "정지 · " : "") + "→ " + dest.name;
        ctx.font = `bold ${Math.round(9.5 * Math.max(1, sc * 0.9))}px Galmuri11, sans-serif`;
        const w = ctx.measureText(txt).width + 12 * sc, hh = 15 * sc;
        const bx = Math.max(view.ox + 3, Math.min(view.ox + view.mw - w - 3, cx - w / 2));
        const by = Math.max(view.oy + 3, cy - 30 * sc - hh);
        if (inBlock(bx - 2, by - 2, w + 4, hh + 4)) return;
        mark("bubble", bx, by, w, hh);
        ctx.fillStyle = "rgba(58,42,30,.9)";
        roundRect(bx, by, w, hh, 4 * sc); ctx.fill();
        ctx.fillStyle = "#ffe6a0"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(txt, bx + w / 2, by + hh / 2 + 0.5);
      }
    }
  }

  function drawPreview(drag) {
    const z = view.z;
    const path = drag.path;
    ctx.save();
    path.forEach((p, i) => {
      const bad = drag.badSet && drag.badSet[i];
      const occ = drag.cost > state.money;
      ctx.fillStyle = bad || occ ? "rgba(224,74,58,.42)" : "rgba(255,255,255,.34)";
      ctx.fillRect(sx(p.x), sy(p.y), z, z);
      if (!bad && !occ) {
        ctx.strokeStyle = "rgba(255,240,180,.7)"; ctx.lineWidth = 2;
        ctx.strokeRect(sx(p.x) + 2, sy(p.y) + 2, z - 4, z - 4);
      }
    });
    // 점선 경로
    ctx.setLineDash([5, 5]);
    ctx.strokeStyle = drag.cost > state.money ? "#e04a3a" : "#fff6cf";
    ctx.lineWidth = 2; ctx.beginPath();
    path.forEach((p, i) => {
      const x = sx(p.x + 0.5), y = sy(p.y + 0.5);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke(); ctx.setLineDash([]);
    // 값 표시
    const last = path[path.length - 1];
    if (last) {
      const txt = (drag.cost > state.money ? "예산 초과 · " : "") + drag.cost + " G";
      ctx.font = `bold ${Math.round(12 * Math.max(1, SC()))}px Galmuri11, sans-serif`;
      const w = ctx.measureText(txt).width + 16;
      const px = Math.min(cssW - w - 8, sx(last.x + 0.5) + 12), py0 = Math.max(76, sy(last.y + 0.5) - 34);
      const py = inBlock(px - 2, py0 - 2, w + 4, 26) ? Math.min(cssH - 30, blockRect.b + 4) : py0;
      mark("cost", px, py, w, 22);
      ctx.fillStyle = drag.cost > state.money ? "#c0392b" : "#3a2a1e";
      roundRect(px, py, w, 22, 5); ctx.fill();
      ctx.fillStyle = "#fff6e2"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(txt, px + w / 2, py + 11.5);
    }
    ctx.restore();
  }

  // ── 파티클 ─────────────────────────────────────────────
  function add(p) { if (particles.length < 240) particles.push(p); }
  function spark(x, y, n, col) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2, sp = 20 + Math.random() * 60;
      add({ type: "spark", x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 20, life: 0.5, max: 0.5, col: col || "#ffe08a", size: 1 + Math.random() * 2 });
    }
  }
  function smoke(x, y, dir, small, express) {
    add({ type: "smoke", x, y, vx: (Math.random() - 0.5) * 7 - (dir === "e" ? 9 : dir === "w" ? -9 : 0), vy: -14 - Math.random() * 9, life: express ? 1.15 : 0.95, max: express ? 1.15 : 0.95, size: (small ? 1.7 : express ? 2.7 : 2.2) + Math.random() * 2.2, dark: !!express });
  }
  function coinBurst(x, y, n) {
    for (let i = 0; i < n; i++) {
      const a = -Math.PI / 2 + (Math.random() - 0.5) * 2.2, sp = 50 + Math.random() * 70;
      add({ type: "coin", x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, life: 0.75, max: 0.75, size: 4 });
    }
  }
  function popup(x, y, text, col, size) {
    x = Math.max(0.55, Math.min(RC.W - 0.55, x));
    y = Math.max(0.55, Math.min(RC.H - 0.3, y));
    add({ type: "text", x, y, vx: 0, vy: -26, life: 1.1, max: 1.1, text: text, col: col || "#fff6cf", size: size || 12 });
  }
  function dust(x, y) {
    for (let i = 0; i < 3; i++) add({ type: "dust", x, y, vx: (Math.random() - 0.5) * 24, vy: -8 - Math.random() * 10, life: 0.45, max: 0.45, size: 2 + Math.random() * 2 });
  }

  function updateParticles(dt) {
    for (let i = particles.length - 1; i >= 0; i--) {
      const p = particles[i];
      p.life -= dt;
      if (p.life <= 0) { particles.splice(i, 1); continue; }
      p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.type === "coin") p.vy += 260 * dt;
      if (p.type === "spark") p.vy += 120 * dt;
      if (p.type === "text") p.vy *= 0.96;
    }
  }

  function drawParticles() {
    const sc = SC();
    particles.forEach((p) => {
      const a = Math.max(0, p.life / p.max);
      const x = sx(p.x), y = sy(p.y);
      if (p.type === "smoke") {
        ctx.globalAlpha = a * (p.dark ? 0.5 : 0.4);
        ctx.fillStyle = p.dark ? "#8c8b8a" : "#f7fbfd";
        ctx.beginPath(); ctx.arc(x, y, p.size * sc * (1.5 - a * 0.5), 0, 7); ctx.fill();
        ctx.globalAlpha = a * (p.dark ? 0.3 : 0.22); ctx.fillStyle = p.dark ? "#5f5c58" : "#cfdde6";
        ctx.beginPath(); ctx.arc(x + 1 * sc, y + 1 * sc, p.size * sc * 1.1, 0, 7); ctx.fill();
      } else if (p.type === "puff") {
        ctx.globalAlpha = a * (p.ember ? 0.85 : 0.55);
        ctx.fillStyle = p.col || "#d8d2c6";
        ctx.beginPath(); ctx.arc(x, y, p.size * sc * (1.4 - a * 0.6), 0, 7); ctx.fill();
        if (p.ember) {
          ctx.globalAlpha = a; ctx.fillStyle = "#fff0b0";
          ctx.fillRect(Math.round(x), Math.round(y), Math.max(1, 1.4 * sc), Math.max(1, 1.4 * sc));
        }
      } else if (p.type === "streak") {
        ctx.globalAlpha = a * 0.55; ctx.fillStyle = "#fff6cf";
        if (p.vertical) ctx.fillRect(Math.round(x), Math.round(y), Math.max(1, sc), Math.max(1, p.len * sc));
        else ctx.fillRect(Math.round(x), Math.round(y), Math.max(1, p.len * sc), Math.max(1, sc));
      } else if (p.type === "spark") {
        ctx.globalAlpha = a; ctx.fillStyle = p.col;
        ctx.fillRect(Math.round(x), Math.round(y), Math.max(1, p.size * sc * 0.7), Math.max(1, p.size * sc * 0.7));
      } else if (p.type === "coin") {
        ctx.globalAlpha = a;
        const c = img("ui_coin");
        if (c) ctx.drawImage(c, Math.round(x - p.size * sc / 2), Math.round(y - p.size * sc / 2), p.size * sc, p.size * sc);
      } else if (p.type === "dust") {
        ctx.globalAlpha = a * 0.5; ctx.fillStyle = "#c9b48d";
        ctx.beginPath(); ctx.arc(x, y, p.size * sc, 0, 7); ctx.fill();
      } else if (p.type === "text") {
        ctx.globalAlpha = Math.min(1, a * 1.6);
        ctx.font = `bold ${Math.round(p.size * Math.max(1, sc * 0.82))}px Galmuri11, sans-serif`;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.lineWidth = 3 * sc; ctx.strokeStyle = "rgba(48,32,18,.75)";
        ctx.strokeText(p.text, x, y); ctx.fillStyle = p.col; ctx.fillText(p.text, x, y);
      }
      ctx.globalAlpha = 1;
    });
  }

  RC.R = {
    setup, load, draw, resize, layout, buildStatic, invalidate,
    add, spark, smoke, coinBurst, popup, dust, roundRect,
    view: () => view, sx, sy, scale,
    setBlockRect, overlayBlocked, blockRect: () => blockRect, setDebugLabels,
    party: particles
  };
})(window.RC);

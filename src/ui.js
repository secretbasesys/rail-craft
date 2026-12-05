/* 레일 크래프트 — UI·입력·저장 */
window.RC = window.RC || {};
(function (RC) {
  "use strict";
  const $ = (q) => document.querySelector(q);
  const $$ = (q) => Array.prototype.slice.call(document.querySelectorAll(q));
  const G = RC.G, S = RC.G.S;
  const SAVE_KEY = "rc_save_v1";
  const RUN_KEY = "rc_run_v1";
  let save = { stars: {}, starsM: {}, last: 0, endlessBest: 0, endlessPlays: 0, daily: {}, tipSeen: false, ach: {}, total: {}, diff: "normal" };
  let playing = false, curDef = null, curOpts = null;
  const mode = () => (curOpts && curOpts.mode) || "campaign";
  let lastFrame = 0, hudT = 0, panelT = 0, hintOn = false, ended = false;
  const toasts = [];
  let pointer = { down: false, moved: false, sx: 0, sy: 0, id: null, t: 0 };
  let dropArmT = 0;

  function loadSave() {
    try {
      const raw = localStorage.getItem(SAVE_KEY);
      if (raw) save = Object.assign(save, JSON.parse(raw));
    } catch (e) {}
  }
  function total(k) {
    save.total = save.total || {};
    return save.total[k] || 0;
  }
  function bump(k, v, mode) {
    save.total = save.total || {};
    if (mode === "max") save.total[k] = Math.max(save.total[k] || 0, v);
    else save.total[k] = (save.total[k] || 0) + v;
  }
  function achOf(id) { return RC.ACH.find((a) => a.id === id); }
  function checkAch(notify) {
    let got = [];
    RC.ACH.forEach((a) => {
      if (save.ach[a.id]) return;
      let cur = 0;
      if (a.of === "firstPay") cur = total("firstPay") ? 1 : 0;
      else cur = save.total[a.of] || 0;
      if (cur >= a.goal) {
        save.ach[a.id] = 1;
        got.push(a);
      }
    });
    if (got.length) {
      writeSave();
      got.forEach((a, i) => setTimeout(() => { toast("업적 — " + a.name, "good"); RC.Audio.play("star"); }, i * 260));
    }
    return got;
  }

  function writeSave() {
    try { localStorage.setItem(SAVE_KEY, JSON.stringify(save)); } catch (e) {}
  }

  // ── 진행 중인 판 저장 (새로고침 이어하기) ────────────────
  let autoT = 0;
  function readRun() {
    try {
      const raw = localStorage.getItem(RUN_KEY);
      if (!raw) return null;
      const run = JSON.parse(raw);
      if (!run || run.v !== 2 || !run.state || !run.tiles || !run.trains) return null;
      if (run.mode === "daily" && run.dayKey !== RC.dayKey()) return null;
      if (run.mode === "campaign" && !RC.STAGES[run.stageIndex]) return null;
      return run;
    } catch (e) { return null; }
  }
  function saveRun() {
    if (!playing || !S.def || S.status !== "play") return;
    const snap = G.snapshot();
    if (!snap) return;
    try { localStorage.setItem(RUN_KEY, JSON.stringify(snap)); } catch (e) {}
  }
  function dropRun() {
    try { localStorage.removeItem(RUN_KEY); } catch (e) {}
    updateResume();
  }
  function pushLog(key, item) {
    const arr = save[key] = Array.isArray(save[key]) ? save[key] : [];
    arr.unshift(item);
    while (arr.length > 5) arr.pop();
  }
  function agoText(at) {
    const s = Math.max(0, Math.round((Date.now() - (at || 0)) / 1000));
    if (s < 60) return "방금 전";
    if (s < 3600) return Math.round(s / 60) + "분 전";
    return Math.round(s / 3600) + "시간 전";
  }
  function runTitle(run) {
    const def = G.runDef(run);
    if (run.mode === "endless") return "무한 배차";
    if (run.mode === "daily") return "오늘의 노선";
    return def.name + (run.master ? " · 특급" : "");
  }
  function runMeta(run) {
    const st = run.state, goal = G.runDef(run).goal || 0;
    if (run.mode === "endless") return "운송 " + st.delivered + "개 · " + fmtTime(st.time) + " 경과";
    return "화물 " + st.delivered + (goal ? "/" + goal : "") + " · 남은 " + fmtTime(Math.max(0, st.limit - st.time));
  }
  function updateResume() {
    const card = $("#resumeCard");
    if (!card) return;
    const run = readRun();
    if (!run) { card.classList.add("hidden"); return; }
    $("#resumeName").textContent = runTitle(run);
    $("#resumeMeta").textContent = runMeta(run);
    const kick = card.querySelector(".resume-k");
    if (kick) kick.textContent = "저장된 판 · " + agoText(run.at);
    card.classList.remove("hidden");
  }

  function iconSet() {
    $$("img[data-icon]").forEach((im) => {
      const k = "ui_" + im.getAttribute("data-icon");
      if (window.RC_ASSETS && window.RC_ASSETS[k]) im.src = window.RC_ASSETS[k];
    });
    if (window.RC_ASSETS && window.RC_ASSETS.key_title) $("#titleArt").src = window.RC_ASSETS.key_title;
  }

  function classify() {
    const w = window.innerWidth, h = window.innerHeight;
    document.body.classList.toggle("desktop", w >= 900);
    document.body.classList.toggle("wide", w > h && h < 560);
    RC.R.layout();
  }

  function show(id) {
    ["scrTitle", "scrMap", "scrPause", "scrDaily", "scrEndless", "scrResult", "scrHelp", "scrAch", "scrCodex"].forEach((s) => {
      $("#" + s).classList.toggle("hidden", s !== id);
    });
  }
  function hideScreens() {
    ["scrTitle", "scrMap", "scrPause", "scrDaily", "scrEndless", "scrResult", "scrHelp", "scrAch", "scrCodex"].forEach((s) => $("#" + s).classList.add("hidden"));
  }

  let pendingToast = null;
  function introVisible() {
    const el = $("#stageIntro");
    return el && !el.classList.contains("hidden") && !el.classList.contains("hide");
  }

  const toastQ = [];
  let toastTimer = null;
  function toast(msg, kind) {
    if (!msg) return;
    if (introVisible()) { pendingToast = { msg: msg, kind: kind }; return; }
    toastQ.push({ msg: msg, kind: kind });
    while (toastQ.length > 3) toastQ.shift();
    pumpToast();
  }

  function pumpToast() {
    if (toastTimer || !toastQ.length) return;
    const item = toastQ.shift();
    const box = $("#toasts");
    const el = document.createElement("div");
    el.className = "toast " + (item.kind || "");
    el.textContent = item.msg;
    box.appendChild(el);
    while (box.children.length > 1) box.removeChild(box.firstChild);
    toastTimer = setTimeout(() => {
      if (el.parentNode) el.parentNode.removeChild(el);
      toastTimer = null;
      pumpToast();
    }, 2200);
  }

  function fmtTime(t) {
    t = Math.max(0, Math.round(t));
    return Math.floor(t / 60) + ":" + (t % 60 < 10 ? "0" : "") + (t % 60);
  }

  function starsOf(n) {
    return '<img src="' + (window.RC_ASSETS ? RC_ASSETS.ui_star : "") + '" class="' + (n >= 1 ? "on" : "") + '" alt="">' +
      '<img src="' + (window.RC_ASSETS ? RC_ASSETS.ui_star : "") + '" class="' + (n >= 2 ? "on" : "") + '" alt="">' +
      '<img src="' + (window.RC_ASSETS ? RC_ASSETS.ui_star : "") + '" class="' + (n >= 3 ? "on" : "") + '" alt="">';
  }

  // ── 시작 ──────────────────────────────────────────────
  function startStage(i, master) {
    const base = RC.STAGES[i];
    const def = master ? RC.masterDef(base) : base;
    curDef = def;
    curOpts = { mode: "campaign", stageIndex: i, seed: 1000 + i * 37, tutorial: (i === 0 && !save.tipSeen), master: !!master };
    beginPlay();
  }

  function startEndless() {
    curDef = RC.ENDLESS;
    curOpts = { mode: "endless", stageIndex: 0, seed: (Date.now() % 99991) + 7 };
    beginPlay();
  }

  function startDaily() {
    const day = RC.dayKey();
    const def = RC.dailyStage(day);
    curDef = def;
    curOpts = { mode: "daily", stageIndex: 0, seed: 90000 + (day.replace(/-/g, "") % 7777), rateMul: 1, speedMul: def.speedMul || 1, payMul: def.payMul || 1 };
    save.daily[day] = save.daily[day] || { best: 0, plays: 0 };
    save.daily[day].plays++;
    writeSave();
    beginPlay();
  }

  function beginPlay(resume) {
    ended = false; playing = true;
    hideScreens();
    $("#hud").classList.remove("hidden");
    $("#bottomBar").classList.remove("hidden");
    $("#stationBoard").classList.remove("hidden");
    $("#trainStrip").classList.remove("hidden");
    $("#goalBar").classList.remove("hidden");
    $("#goalBar").style.bottom = "auto";
    $("#panel").classList.remove("hidden");
    $("#hint").classList.add("hidden");
    $("#stationCard").classList.add("hidden");
    $("#trainCard").classList.add("hidden");
    G.setToast(toast); G.setSfx(RC.Audio.play);
    if (resume) G.restore(resume); else G.start(curDef, curOpts);
    // 새로 시작한 판은 바로 저장 — 1.6초 안에 새로고침해도 이 판이 이어집니다
    if (!resume) { autoT = 0; saveRun(); }
    S.speed = 1; S.tool = "build";
    $("#btnBuild").classList.add("on"); $("#btnRemove").classList.remove("on");
    RC.R.buildStatic(S);
    classify();
    RC.Audio.unlock();
    buildLegend();
    S.selectedStation = -1;
    hintOn = !resume && !!(curOpts.tutorial && curDef.id === 0);
    if (hintOn) {
      const f = S.stations[0], t = S.stations[1];
      if (f && t) {
        S.tutorial = true;
        S.tutorialTo = { x: t.x, y: t.y };
      }
    }
    RC.Audio.setMood(curDef.biome === "snow" ? "snow" : (curDef.id >= 5 ? "busy" : "day"));
    boardSig = ""; panelSig = ""; tsSig = "";
    autoT = 0;
    if (resume) {
      toast("이어서 달립니다 — " + runTitle(resume) + " · " + runMeta(resume), "info");
    } else if (!(curOpts.tutorial && curDef.id === 0)) showStageIntro();
    updateHUD(true);
    updateHint();
    // 시작 안내는 스테이지 소개 카드가 대신합니다
  }

  function resumeRun() {
    const run = readRun();
    if (!run) { updateResume(); showMap(); return; }
    curDef = G.runDef(run);
    curOpts = G.runOpts(run);
    RC.Audio.unlock(); RC.Audio.play("click");
    beginPlay(run);
  }

  let introTimer = null;
  function showStageIntro() {
    const el = $("#stageIntro");
    const kicker = mode() === "endless" ? "ENDLESS" : mode() === "daily" ? "TODAY'S ROUTE" : (S.master ? "MASTER · STAGE " + (curDef.id + 1) : "STAGE " + (curDef.id + 1));
    el.innerHTML = '<span class="si-kicker">' + kicker + "</span><h3>" + curDef.name + "</h3>" +
      "<p>" + (curDef.goal ? "화물 " + curDef.goal + "개 운송 · " + fmtTime(curDef.time) + " · 별 3까지 적체 0" : "최대 " + Math.round(curDef.time / 60) + "분 · 적체 " + S.lostLimit + "회까지") + "</p>";
    el.classList.remove("hidden", "hide");
    el.style.display = "";
    requestAnimationFrame(() => {
      const tb = el.getBoundingClientRect();
      const toasts = $("#toasts");
      if (toasts) toasts.style.top = Math.round(tb.bottom + 6) + "px";
      // 소개 카드 아래에서는 캔버스 라벨(목적지 말풍선·특송 배지·역 이름표)을 그리지 않습니다
      RC.R.setBlockRect({ l: tb.left - 3, t: tb.top - 3, r: tb.right + 3, b: tb.bottom + 3 });
    });
    clearTimeout(introTimer);
    introTimer = setTimeout(() => {
      el.classList.add("hide");
      const toasts = $("#toasts"); if (toasts) toasts.style.top = "";
      RC.R.setBlockRect(null);
      setTimeout(() => {
        el.classList.add("hidden");
        if (pendingToast) { const p = pendingToast; pendingToast = null; toast(p.msg, p.kind); }
      }, 400);
    }, 2600);
  }

  // ── 화면 ──────────────────────────────────────────────
  function showMap() {
    playing = false;
    RC.R.setBlockRect(null);
    $("#hud").classList.add("hidden");
    $("#bottomBar").classList.add("hidden");
    $("#stationBoard").classList.add("hidden");
    $("#trainStrip").classList.add("hidden");
    $("#goalBar").classList.add("hidden");
    $("#panel").classList.add("hidden");
    $("#hint").classList.add("hidden");
    $("#stationCard").classList.add("hidden");
    $("#trainCard").classList.add("hidden");
    buildStageGrid();
    show("scrMap");
    updateTitleMeta();
  }

  function updateTitleMeta() {
    const cleared = Object.keys(save.stars).filter((k) => save.stars[k] > 0).length;
    const st = Object.keys(save.stars).reduce((a, k) => a + (save.stars[k] || 0), 0);
    $("#metaStages").textContent = cleared;
    $("#metaStars").textContent = st;
    $("#metaBest").textContent = save.endlessBest || 0;
    updateResume();
    const got = Object.keys(save.ach || {}).length;
    $("#achTitleN").textContent = got + "/" + RC.ACH.length;
  }

  function starsSum(map) {
    return Object.keys(map || {}).reduce((a, k) => a + (map[k] || 0), 0);
  }

  function setDiff(d) {
    save.diff = d === "master" ? "master" : "normal";
    writeSave();
    buildStageGrid();
  }

  function buildStageGrid() {
    const g = $("#stageGrid");
    g.innerHTML = "";
    const master = save.diff === "master";
    $$("#diffToggle button").forEach((b) => b.classList.toggle("on", b.dataset.d === (master ? "master" : "normal")));
    const note = $("#diffNote");
    if (note) note.textContent = master ? "예산 -25% · 화물 +25% · 목표 +25%" : "예산 · 목표 기본";
    document.body.classList.toggle("master-mode", master);
    RC.STAGES.forEach((base, i) => {
      const unlocked = i === 0 || (save.stars[i - 1] || 0) >= 1;
      const st = master ? (save.starsM[i] || 0) : (save.stars[i] || 0);
      const d = master ? RC.masterDef(base) : base;
      const card = document.createElement("button");
      card.className = "stage-card" + (unlocked ? "" : " locked") + (master ? " mcard" : "");
      card.dataset.stage = i;
      const bg = {
        plain: "linear-gradient(135deg,#cdeeb2,#98d47a)", river: "linear-gradient(135deg,#c9e8f8,#8cc7e6)",
        coal: "linear-gradient(135deg,#d9d2c2,#a9a394)", iron: "linear-gradient(135deg,#f3d2b6,#dba57e)",
        port: "linear-gradient(135deg,#cfeaf0,#9bcfdc)", canyon: "linear-gradient(135deg,#f5e0b0,#dcb87a)",
        snow: "linear-gradient(135deg,#f2f7fd,#c9dcec)", metro: "linear-gradient(135deg,#e7dcf7,#bdb2e0)"
      }[base.biome];
      const best = (save.bestM || {})[i];
      card.innerHTML = '<div class="sc-bg" style="background:' + bg + '"></div>' +
        '<span class="sc-no">' + (i + 1) + " · " + RC.BIOME_NAME[base.biome] + (master ? ' <b class="sc-mtag">특급</b>' : "") + "</span>" +
        "<h3>" + base.name + "</h3><p>" + base.sub + "</p>" +
        '<p class="sc-meta"><span>화물 ' + d.goal + "개</span><span>" + fmtTime(d.time) + "</span><span>예산 " + d.budget + "</span>" + (best ? "<span>최고 " + fmtTime(best) + "</span>" : "") + "</p>" +
        '<p class="sc-star-note"><span>별 3</span><span>적체 0</span><span>' + fmtTime(Math.round(d.time * 0.74)) + " 이내</span>" + (master ? "<span>별 따로 쌓임</span>" : "") + "</p>" +
        '<div class="sc-stars">' + starsOf(st) + "</div>" +
        (unlocked ? '<span class="sc-go">' + (master ? "특급 출발" : "출발") + "</span>" : '<span class="sc-lock">잠김</span>');
      card.onclick = () => {
        RC.Audio.unlock(); RC.Audio.play("click");
        if (!unlocked) { toast("이전 지역을 완주하면 열립니다", "info"); return; }
        startStage(i, master);
      };
      g.appendChild(card);
    });
    $("#mapStars").textContent = starsSum(master ? save.starsM : save.stars);
  }

  function openSheet(id) { show(id); }
  function openPause() {
    if (!playing) return;
    S.paused = true;
    G.cancelDrag();
    saveRun();
    $("#pauseSub").textContent = curDef.name + " · 화물 " + S.delivered + "/" + (curDef.goal || "∞") + " · " + fmtTime(Math.max(0, S.limit - S.time)) + " 남음";
    $("#btnPauseSound").textContent = RC.Audio.isMuted() ? "소리 꺼짐" : "소리 켜짐";
    $("#btnPauseMusic").textContent = RC.Audio.isMusic() ? "음악 켜짐" : "음악 꺼짐";
    openSheet("scrPause");
  }
  function closePause() {
    show("");
    $("#scrPause").classList.add("hidden");
    S.paused = false;
  }

  function openDaily() {
    const day = RC.dayKey(), def = RC.dailyStage(day);
    const rec = save.daily[day] || { best: 0, plays: 0 };
    $("#dailyDate").textContent = day + " · 오늘만 열리는 노선";
    $("#dailyGoal").textContent = def.goal;
    const box = $("#dailyMods"); box.innerHTML = "";
    def.mods.forEach((m) => {
      const el = document.createElement("div"); el.className = "dmod";
      el.innerHTML = "<b>" + m.name + "</b><span>" + m.desc + "</span>";
      box.appendChild(el);
    });
    $("#dailyBest").textContent = rec.best || 0;
    $("#dailyTime").textContent = rec.clear ? fmtTime(rec.time || 0) : "—";
    $("#dailyStages").textContent = rec.plays || 0;
    buildDailyRecs(day);
    show("scrDaily");
  }

  // 날짜별 기록 — 완주한 날은 완주 시간, 아직이면 버틴 시간
  function buildDailyRecs(today) {
    const box = $("#dailyRecs");
    if (!box) return;
    const days = Object.keys(save.daily || {}).filter((k) => /^\d{4}-\d{2}-\d{2}$/.test(k)).sort().reverse().slice(0, 5);
    if (!days.length) {
      box.innerHTML = '<p class="rec-empty">아직 기록이 없습니다 — 오늘의 노선을 달려 보세요.</p>';
      return;
    }
    box.innerHTML = days.map((k) => {
      const r = save.daily[k] || {};
      const md = k.slice(5).replace("-", ".");
      const n = r.best || 0;
      const t = r.clear ? (r.time || 0) : (r.last || 0);
      const cls = "rec-row" + (k === today ? " on" : "") + (r.clear ? " clear" : "");
      return '<div class="' + cls + '"><span class="rec-d">' + md + (k === today ? " <b>오늘</b>" : "") + '</span>' +
        '<b class="rec-n">' + n + '</b><span class="rec-t">' + (t ? fmtTime(t) : "—") + '</span>' +
        '<i class="rec-b">' + (r.clear ? "완주" : "도전") + '</i></div>';
    }).join("");
  }

  function buildEndlessRecs() {
    const box = $("#endlessRecs");
    if (!box) return;
    const log = Array.isArray(save.endlessLog) ? save.endlessLog : [];
    if (!log.length) {
      box.innerHTML = '<p class="rec-empty">아직 기록이 없습니다 — 첫 배차를 시작해 보세요.</p>';
      return;
    }
    const best = save.endlessBest || 0;
    let marked = false;
    box.innerHTML = log.slice(0, 3).map((r) => {
      const isBest = !marked && r.n === best;
      if (isBest) marked = true;
      return '<div class="rec-row' + (isBest ? " best" : "") + '"><span class="rec-d">' + (r.d || "").slice(5).replace("-", ".") + '</span>' +
        '<b class="rec-n">' + (r.n || 0) + '</b><span class="rec-t">' + fmtTime(r.t || 0) + '</span>' +
        '<i class="rec-b">' + (isBest ? "최고" : "") + '</i></div>';
    }).join("");
  }

  function openEndless() {
    // 규칙 문구는 RC.ENDLESS 한 표에서 만듭니다 (게임 규칙과 문구가 어긋나지 않게)
    const ED = RC.ENDLESS;
    $("#endlessRules").innerHTML =
      "<li>최대 <b>" + Math.round(ED.time / 60) + "분</b> 동안 화물을 나릅니다. " + ED.spawnEvery + "초마다 새 역이 열립니다.</li>" +
      "<li>화물이 <b>" + ED.lostLimit + "번</b> 넘치면 배차가 끝납니다. " + ED.capEvery + "초마다 역 한도가 +1 넓어집니다.</li>" +
      "<li>" + Math.round(ED.relaxAt / 60) + "분이 지나면 화물이 넘칠 때 <b>" + ED.relaxGap + "초에 하나</b>만 잃습니다.</li>" +
      "<li>점수는 <b>운송한 화물 수</b> — 최고 기록에 도전하세요.</li>";
    $("#endlessBest").textContent = save.endlessBest || 0;
    $("#endlessBestT").textContent = fmtTime(save.endlessBestT || 0);
    $("#endlessPlays").textContent = save.endlessPlays || 0;
    buildEndlessRecs();
    // 빈 회색 상자 대신 실제 게임 픽셀 아트로 쌓은 띠 — 늘어나는 노선을 한눈에
    const art = $("#endlessArt");
    const A = window.RC_ASSETS || {};
    art.innerHTML = '<div class="ea-strip">' +
      '<img class="ea-st" src="' + (A.st_iron || "") + '" alt="">' +
      '<img class="ea-loco" src="' + (A.loco_e || "") + '" alt="">' +
      '<span class="ea-more">＋</span>' +
      '<img class="ea-st" src="' + (A.st_port || "") + '" alt="">' +
      '<img class="ea-st" src="' + (A.st_town || "") + '" alt="">' +
      '</div><span class="ea-chip">역이 계속 열립니다</span>';
    show("scrEndless");
  }

  function openAch() {
    buildAch();
    show("scrAch");
  }
  function achProgress(a) {
    let cur = 0;
    if (a.of === "firstPay") cur = total("firstPay") ? 1 : 0;
    else cur = save.total[a.of] || 0;
    return Math.min(a.goal, cur);
  }

  function buildAch() {
    const box = $("#achBody");
    box.innerHTML = "";
    let got = 0;
    RC.ACH.forEach((a) => {
      const cur = achProgress(a);
      const on = !!save.ach[a.id];
      if (on) got++;
      const el = document.createElement("div");
      el.className = "ach" + (on ? " on" : "");
      const pct = Math.round((cur / a.goal) * 100);
      el.innerHTML = '<div class="ico">' + (on ? "★" : "☆") + '</div><div class="txt"><b>' + a.name + '</b><p>' + a.desc + '</p>' +
        '<div class="bar"><u style="width:' + pct + '%"></u></div></div><div class="num">' + cur + "/" + a.goal + "</div>";
      box.appendChild(el);
    });
    $("#achSub").textContent = got + " / " + RC.ACH.length + " 달성";
  }

  function openHelp() { show("scrHelp"); }

  // ── 철도 도감 ──────────────────────────────────────────
  let codexTab = "cargo";
  function openCodex(tab) {
    save.total = save.total || {};
    if (!save.total.codex) { save.total.codex = 1; writeSave(); }
    buildCodex(tab || codexTab);
    show("scrCodex");
    checkAch(true);
  }

  function buildCodex(tab) {
    codexTab = tab;
    $$("#codexTabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
    const box = $("#codexBody");
    const sub = $("#codexSub");
    const ic = (k) => '<img src="' + (RC_ASSETS["cargo_" + k] || "") + '" alt="">';
    const sic = (t) => '<img src="' + (RC_ASSETS["st_" + t] || "") + '" alt="">';
    if (tab === "cargo") {
      sub.textContent = "화물 5종 — 생산에서 소비까지";
      box.innerHTML = '<p class="cx-lead">소비처가 없으면 화물은 쌓이지 않고 사라집니다. 사슬을 끝까지 이으세요.</p>' +
        RC.CODEX.cargo.map((c) => '<div class="cx-row">' + ic(c.kind) +
          '<div class="cx-t"><b>' + RC.CARGO[c.kind].name + '</b><span>' + c.from + " → " + c.to + '</span></div>' +
          '<p>' + c.note + '</p></div>').join("") +
        '<div class="cx-chain">밀 → 마을 · 석탄 → 제철소 → 강철 → 항구 → 생선 → 마을·도시 · 여행객 → 도시</div>';
    } else if (tab === "stations") {
      sub.textContent = "역 6종 — 생산·가공·소비";
      box.innerHTML = RC.CODEX.stations.map((s) => '<div class="cx-row">' + sic(s.type) +
        '<div class="cx-t"><b>' + RC.STATION[s.type].name + ' <em class="cx-role r-' + s.type + '">' + s.role + '</em></b>' +
        '<span>' + s.line + '</span></div><p>' + s.note + '</p></div>').join("") +
        '<p class="cx-foot">가공역은 원료가 도착하면 다음 가공이 25% 빨라지고, 연기가 짙어집니다.</p>';
    } else if (tab === "terrain") {
      sub.textContent = "지형 4종 — 선로 값";
      const col = { grass: "#98d47a", forest: "#4f8f52", water: "#6fb6da", rock: "#9a8f7e" };
      box.innerHTML = '<p class="cx-lead">선로는 지날 때마다 값을 치릅니다. 철거하면 60%를 돌려받습니다.</p>' +
        RC.CODEX.terrain.map((t) => '<div class="cx-row"><i class="cx-sw" style="background:' + col[t.key] + '"></i>' +
          '<div class="cx-t"><b>' + RC.TERRAIN[t.key].name + '</b><span>' + RC.TERRAIN[t.key].cost + ' G / 칸</span></div>' +
          '<p>' + t.note + '</p></div>').join("");
    } else {
      sub.textContent = "특수 기믹 — 알고 있으면 빠릅니다";
      box.innerHTML = RC.CODEX.gimmick.map((g) => '<div class="cx-gim"><b>' + g.name + '</b><p>' + g.desc + '</p></div>').join("");
    }
  }

  function closeCodex() {
    if (playing) { show("scrPause"); S.paused = true; }
    else { show("scrTitle"); updateTitleMeta(); }
  }

  // ── 결과 ──────────────────────────────────────────────
  function onEnd(result, stars) {
    ended = true;
    playing = false;
    dropRun();
    G.cancelDrag();
    RC.R.setBlockRect(null);
    // 결과 화면 뒤에 스테이지 소개 카드가 남지 않게
    clearTimeout(introTimer);
    const si = $("#stageIntro");
    if (si) { si.classList.add("hidden"); }
    const win = result === "won";
    // 한 판 결과 저장
    if (mode() === "campaign" && win) {
      if (S.master) {
        save.starsM = save.starsM || {};
        save.starsM[curDef.id] = Math.max(save.starsM[curDef.id] || 0, stars);
        save.bestM = save.bestM || {};
        if (!save.bestM[curDef.id] || S.time < save.bestM[curDef.id]) save.bestM[curDef.id] = Math.round(S.time);
      } else {
        save.stars[curDef.id] = Math.max(save.stars[curDef.id] || 0, stars);
        save.best = save.best || {};
        if (!save.best[curDef.id] || S.time < save.best[curDef.id]) save.best[curDef.id] = Math.round(S.time);
        save.last = Math.min(RC.STAGES.length - 1, curDef.id + 1);
      }
    }
    if (mode() === "endless") {
      save.endlessBest = Math.max(save.endlessBest || 0, S.delivered);
      save.endlessPlays = (save.endlessPlays || 0) + 1;
      save.endlessBestT = Math.max(save.endlessBestT || 0, Math.round(S.time));
      pushLog("endlessLog", { d: RC.dayKey(), n: S.delivered, t: Math.round(S.time) });
    }
    if (mode() === "daily") {
      const day = curDef.dayKey;
      const rec = save.daily[day] = save.daily[day] || { best: 0, plays: 0 };
      rec.best = Math.max(rec.best || 0, S.delivered);
      rec.last = Math.round(S.time);
      if (win) {
        rec.clear = 1;
        rec.time = rec.time ? Math.min(rec.time, Math.round(S.time)) : Math.round(S.time);
      }
    }
    // 누적 기록
    bump("delivered", S.delivered);
    bump("comboMax", S.combo, "max");
    bump("trainsMax", S.trains.length, "max");
    bump("capMax", Math.max.apply(null, S.stations.map((x) => x.cap)), "max");
    bump("wagons", S.wagonLv, "max");
    if (S.delivered > 0) bump("firstPay", 1);
    if (mode() === "campaign") {
      const vals = Object.keys(save.stars).map((k) => save.stars[k] || 0);
      save.total.stars = vals.reduce((a, b) => a + b, 0);
      save.total.clears = vals.filter((v) => v > 0).length;
      save.total.perfect = vals.filter((v) => v >= 3).length;
      save.total.masterClears = Object.keys(save.starsM || {}).filter((k) => (save.starsM[k] || 0) > 0).length;
      if (win && S.lost === 0) bump("clean", 1);
    }
    bump("goldTotal", Math.round(S.stats.earned));
    bump("express", S.stats.express || 0);
    bump("rush", S.rushDone || 0);
    if (mode() === "endless") bump("endless", S.delivered, "max");
    if (mode() === "daily" && win) bump("daily", 1);
    writeSave();
    checkAch(true);
    $("#stationCard").classList.add("hidden");
    try { updateHUD(true); } catch (e) {}
    setTimeout(() => {
      showResult(win, stars);
    }, win ? 900 : 700);
  }

  function showResult(win, stars) {
    $("#resultKicker").textContent = mode() === "endless" ? (win ? "DISPATCH COMPLETE" : "DISPATCH OVER")
      : mode() === "daily" ? "TODAY'S ROUTE" : (S.master ? (win ? "MASTER CLEAR" : "MASTER · TIME UP") : (win ? "STAGE CLEAR" : "TIME UP"));
    let title = win ? curDef.name + " 완주" : curDef.name + " · 시간 초과";
    if (mode() === "endless") title = win ? "배차 종료" : "배차 종료 — 적체 " + S.lost + "회";
    if (mode() === "daily") title = "오늘의 노선 · " + S.delivered + "개 운송";
    $("#resultTitle").textContent = title;
    const starN = win ? stars : 0;
    $("#resultStars").innerHTML = starsOf(starN).replace(/<img/g, '<img');
    $$("#resultStars img").forEach((im, i) => { im.classList.toggle("on", i < starN); });
    $("#rDelivered").textContent = S.delivered;
    $("#rLost").textContent = S.lost;
    $("#rTime").textContent = fmtTime(S.time);
    $("#rGold").textContent = Math.round(S.stats.earned);
    let note = "";
    if (win) {
      if (stars < 3) {
        const missing = [];
        if (S.lost > 0) missing.push("적체 0회");
        if (S.time > S.limit * 0.74) missing.push("제한 시간 74% 안에 완주");
        note = "별 3개까지 — " + missing.join(" · ");
      } else note = "완벽한 배차입니다 — 별 3개를 모두 모았습니다.";
    } else {
      note = "다시 도전하면 선로를 더 효율적으로 깔 수 있습니다.";
    }
    if (mode() === "endless") note = "최고 기록 " + (save.endlessBest || 0) + "개 · 최장 " + fmtTime(save.endlessBestT || 0) + " · 다시 도전해 보세요.";
    if (mode() === "daily") {
      const rec = save.daily[curDef.dayKey] || {};
      note = "오늘 최고 " + (rec.best || 0) + "개" + (rec.time ? " · 최단 완주 " + fmtTime(rec.time) : "");
    }
    if (S.master && mode() === "campaign") note = "특급 별 " + ((save.starsM || {})[curDef.id] || 0) + "/3 · 일반 별과 따로 쌓입니다";
    $("#resultNote").textContent = note;
    const hasNext = mode() === "campaign" && win && curDef.id < RC.STAGES.length - 1;
    const otherMode = mode() !== "campaign";
    $("#btnNext").classList.toggle("hidden", !(hasNext || otherMode));
    $("#btnNext").textContent = hasNext ? "다음 지역" : "다시 도전";
    $("#btnNext").onclick = () => {
      if (hasNext) startStage(curDef.id + 1, S.master);
      else if (otherMode) beginPlay();
      else showMap();
    };
    $("#btnRetry").classList.toggle("hidden", !(mode() === "campaign"));
    $("#btnResultMap").classList.toggle("hidden", otherMode);
    show("scrResult");
    if (win) RC.Audio.play("star");
  }

  // ── HUD ───────────────────────────────────────────────
  let lastHud = {};
  function setText(id, val) { if (lastHud[id] !== val) { lastHud[id] = val; const el = $("#" + id); if (el) el.textContent = val; } }

  function updateHUD(force) {
    const st = G.summary();
    setText("hudGold", String(Math.round(st.money)));
    setText("hudDelivered", String(st.delivered));
    setText("hudGoal", st.goal ? "/" + st.goal : "");
    setText("hudTime", fmtTime(st.left));
    $("#hudTime").parentNode.classList.toggle("low", st.left <= 20 && st.status === "play");
    setText("speedLbl", S.paused ? "Ⅱ" : S.speed === 2 ? "2×" : "1×");
    const combo = $("#hudCombo");
    if (S.comboMul > 1.001) {
      combo.classList.remove("hidden");
      setText("hudCombo", "×" + (Math.round(S.comboMul * 100) / 100) + " · " + S.combo + "연속");
    } else combo.classList.add("hidden");
    if (document.body.classList.contains("desktop")) {
      if (st.lost) setText("panelLost", "적체 " + st.lost + "/" + (st.lostLimit || 12));
      else setText("panelLost", "");
    }
    let obj = "";
    if (S.tutorial) obj = "농장에서 마을로 드래그해 선로를 그으세요";
    else if (S.selectedStation >= 0) {
      const info = G.stationInfo(S.selectedStation);
      if (info) obj = info.name + " — 대기 " + info.out + "/" + info.cap;
    }
    if (!obj) {
      if (S.status !== "play") obj = "배차 종료";
      else if (S.money < S.trainCost) obj = "화물을 나르면 골드가 쌓입니다";
      else obj = curDef.tip || "선로를 이어 화물을 나르세요";
    }
    setText("hudObjective", obj);
    $("#btnTrain").classList.toggle("dim", st.money < S.trainCost);
    $("#btnWagon").classList.toggle("dim", st.money < S.wagonCost || S.wagonLv >= 3);
    setText("trainCost", String(S.trainCost));
    setText("wagonCost", String(S.wagonCost));
    if (S.combo >= 10 && !save.ach.combo10) { bump("comboMax", S.combo, "max"); checkAch(true); }
    updateStationBoard();
    updateTrainStrip();
    updateGoalBar(st);
    updateStationCard();
    updateTrainCard();
    // 데스크톱 패널
    if (document.body.classList.contains("desktop") && !$("#panel").classList.contains("hidden")) {
      setText("panelStage", curDef.name);
      setText("panelGoal", (curDef.goal ? "화물 " + curDef.goal + "개 운송" : "최대한 많이") + " · " + fmtTime(st.left));
      setText("panelGold", String(Math.round(st.money)));
      setText("panelTrains", String(st.trains));
      setText("panelCap", String(st.capacity));
      setText("pTrainCost", S.trainCost + " G");
      const ps = $("#panelSel");
      if (S.selectedStation >= 0) {
        const info = G.stationInfo(S.selectedStation);
        ps.classList.remove("hidden");
        setText("psName", info.name + " · " + info.out + "/" + info.cap);
        const psu = $("#psUp");
        const capMax = mode() === "endless" ? 16 : 12;
        psu.textContent = info.cap >= capMax ? "한도 최대" : "대기 한도 +1 · " + info.capCost + " G";
        psu.disabled = info.cap >= capMax || S.money < info.capCost;
      } else ps.classList.add("hidden");
      setText("pWagonCost", S.wagonCost + " G");
      updatePanel();
      updateStationCard();
      updateTrainCard();
    }
  }

  let boardSig = "";
  function updateStationBoard() {
    if (document.body.classList.contains("desktop")) return;
    const box = $("#sbList");
    if (!box) return;
    let sig = S.stations.map((s) => s.id + ":" + s.out.length + ":" + (S.selectedStation === s.id ? 1 : 0)).join("|");
    if (sig === boardSig) return;
    boardSig = sig;
    box.innerHTML = "";
    S.stations.forEach((s) => {
      const el = document.createElement("button");
      const full = s.out.length >= s.cap, near = s.out.length >= s.cap - 1;
      el.className = "sb-chip" + (S.selectedStation === s.id ? " sel" : "") + (full ? " warn" : "");
      const needs = RC.STATION[s.type].needs.map((k) => '<img src="' + RC_ASSETS["cargo_" + k] + '" alt="">').join("");
      const pct = Math.round((s.out.length / s.cap) * 100);
      el.innerHTML = '<div class="nm">' + s.name + '</div><div class="row">' + RC.STATION[s.type].name + needs +
        '<b class="cnt">' + s.out.length + "/" + s.cap + '</b></div><div class="bar"><i style="width:' + pct + '%"></i></div>';
      el.onclick = () => {
        S.selectedStation = S.selectedStation === s.id ? -1 : s.id;
        RC.Audio.play("click");
        boardSig = ""; panelSig = ""; tsSig = ""; updateHUD(true);
      };
      box.appendChild(el);
    });
  }

  function updateGoalBar(st) {
    const bar = $("#goalBar");
    if (!bar || document.body.classList.contains("desktop")) return;
    const goal = st.goal || 1;
    setText("gbDel", String(st.delivered));
    setText("gbGoal", st.goal ? String(st.goal) : "∞");
    const fill = $("#gbFill");
    if (fill) fill.style.width = Math.min(100, (st.delivered / goal) * 100) + "%";
    setText("gbLost", "적체 " + st.lost + "/" + (st.lostLimit || 12));
    const lostEl = $("#gbLost");
    if (lostEl) lostEl.classList.toggle("warn", st.lost >= (st.lostLimit || 12) * 0.5);
  }

  let tsSig = "";
  function updateTrainStrip() {
    if (document.body.classList.contains("desktop")) return;
    const box = $("#tsList");
    if (!box) return;
    let sig = S.trains.length + "#" + S.trains.map((t) => t.state + ":" + t.cargo.length + ":" + (t.hold ? 1 : 0) + ":" + (t.express ? 1 : 0) + ":" + (S.selectedTrain === t.id ? 1 : 0)).join(",");
    if (sig === tsSig) return;
    tsSig = sig;
    box.innerHTML = "";
    S.trains.forEach((tr, i) => {
      const el = document.createElement("button");
      el.className = "ts-chip" + (tr.hold ? " hold" : "") + (tr.express ? " exp" : "") + (S.selectedTrain === tr.id ? " sel" : "");
      let label = "대기";
      if (tr.state === "move") label = "운송 중";
      else if (tr.state === "haul") label = "빈차 이동";
      else if (tr.state === "load" || tr.state === "deliver") label = "상하차";
      else if (tr.hold) label = "정지";
      const cargo = tr.cargo.map((c) => '<img class="c" src="' + RC_ASSETS["cargo_" + c.kind] + '" alt="">').join("");
      const col = RC.TRAIN_COLORS[((tr.num || 1) - 1) % RC.TRAIN_COLORS.length];
      el.innerHTML = '<span class="tno" style="background:' + col + '">' + (tr.num || (i + 1)) + '</span><b>' +
        (tr.express ? "급행" : label) + '</b>' + cargo;
      el.onclick = () => {
        S.selectedTrain = S.selectedTrain === tr.id ? null : tr.id;
        S.selectedStation = -1;
        RC.Audio.play("click");
        tsSig = ""; updateHUD(true);
      };
      box.appendChild(el);
    });
    if (!S.trains.length) box.innerHTML = '<div class="ts-chip">기차 없음 — 기차를 추가하세요</div>';
  }

  let panelSig = "";
  function updatePanel() {
    const box = $("#panelStations");
    let sig = S.stations.map((s) => s.id + ":" + s.out.length + ":" + (S.selectedStation === s.id ? 1 : 0)).join("|") + "#" + Math.round(S.money);
    if (sig === panelSig) return;
    panelSig = sig;
    box.innerHTML = "";
    S.stations.forEach((s) => {
      const el = document.createElement("button");
      el.className = "pst" + (S.selectedStation === s.id ? " sel" : "");
      const needs = RC.STATION[s.type].needs.map((k) => '<img src="' + RC_ASSETS["cargo_" + k] + '" alt="">').join("");
      el.innerHTML = '<div><div class="nm">' + s.name + '</div><div class="tp">' + RC.STATION[s.type].name + "</div></div>" +
        '<div class="needs">' + needs + '</div><div class="cnt' + (s.out.length >= s.cap ? " full" : "") + '">' + s.out.length + "/" + s.cap + "</div>";
      el.onclick = () => {
        S.selectedStation = S.selectedStation === s.id ? -1 : s.id;
        S.selectedTrain = -1;
        RC.Audio.play("click");
        panelSig = ""; updateHUD(true);
      };
      box.appendChild(el);
    });
  }

  function updateStationCard() {
    const card = $("#stationCard");
    if (S.selectedStation < 0) { card.classList.add("hidden"); return; }    if (!document.body.classList.contains("desktop")) {
      const barEl = $("#bottomBar");
      const bh = barEl ? Math.round(window.innerHeight - barEl.getBoundingClientRect().top) : 66;
      card.style.top = "auto";
      card.style.bottom = (bh + 6) + "px";
    }
    const info = G.stationInfo(S.selectedStation);
    if (!info) { card.classList.add("hidden"); return; }
    card.classList.remove("hidden");
    $("#scName").textContent = info.name;
    $("#scType").textContent = info.typeName;
    const needs = info.needs.map((k) => '<span class="need"><img class="ci" src="' + RC_ASSETS["cargo_" + k] + '">' + RC.CARGO[k].name + "</span>").join("");
    const makes = '<span class="need"><img class="ci" src="' + RC_ASSETS["cargo_" + info.makes] + '">' + RC.CARGO[info.makes].name + " 생산</span>";
    const dests = info.dests.map((d) => d.name + " " + d.n).join(" · ");
    $("#scRow").innerHTML = makes + needs + '<span style="font-size:10px;color:#7a6248">대기 ' + info.out + "/" + info.cap + (dests ? " · " + dests : "") + "</span>";
    const up = $("#scUp");
    const capMax = mode() === "endless" ? 16 : 12;
    up.textContent = info.cap >= capMax ? "대기 한도 " + capMax + "칸 · 최대" : "대기 한도 +1 · " + info.capCost + " G";
    up.disabled = info.cap >= capMax || S.money < info.capCost;
    const sw = $("#scSw");
    sw.classList.toggle("hidden", !info.junction);
    if (info.junction) sw.textContent = "분기 · " + info.prefName;
  }

  let tcSig = "";
  function trainStateLabel(tr) {
    if (tr.hold) return "정지";
    if (tr.state === "move") return "운송 중";
    if (tr.state === "haul") return "빈차 이동";
    if (tr.state === "load" || tr.state === "deliver") return "상하차";
    return "대기";
  }

  function updateTrainCard() {
    const card = $("#trainCard");
    if (!playing || S.status !== "play" || !S.selectedTrain) { card.classList.add("hidden"); tcSig = ""; return; }
    const info = G.trainInfo(S.selectedTrain);
    if (!info) { S.selectedTrain = null; card.classList.add("hidden"); return; }
    if (!document.body.classList.contains("desktop")) {
      const barEl = $("#bottomBar");
      const bh = barEl ? Math.round(window.innerHeight - barEl.getBoundingClientRect().top) : 66;
      card.style.top = "auto";
      card.style.bottom = (bh + 6) + "px";
    }
    card.classList.remove("hidden");
    const sig = [info.num, info.express, info.hold, info.state, info.cargo.length, info.cap, info.dest,
      Math.round(S.money), info.expressCost, info.wagonCost, info.wagonMax].join("|");
    if (sig === tcSig) return;
    tcSig = sig;
    $("#tcName").textContent = "열차 " + info.num + (info.express ? " · 급행" : "");
    $("#tcState").textContent = trainStateLabel(G.findTrain(info.id));
    const cargo = info.cargo.map((k) => '<img class="ci" src="' + RC_ASSETS["cargo_" + k] + '" alt="">').join("");
    $("#tcRow").innerHTML = (cargo || '<span class="tc-empty">빈차</span>') +
      '<span class="tc-cap">화물 ' + info.cargo.length + "/" + info.cap + "</span>" +
      (info.dest ? '<span class="tc-dest">→ ' + info.dest + "</span>" : "");
    $("#tcHold").textContent = info.hold ? "출발" : "정지";
    const ex = $("#tcExpress");
    ex.textContent = info.express ? "급행 완료" : "급행 · " + info.expressCost + " G";
    ex.disabled = info.express || S.money < info.expressCost;
    const wg = $("#tcWagon");
    wg.textContent = info.wagonMax ? "적재 최대" : "적재 +1 · " + info.wagonCost + " G";
    wg.disabled = info.wagonMax || S.money < info.wagonCost;
  }

  function updateHint() {
    const h = $("#hint");
    if (!hintOn || !S.tutorial) { h.classList.add("hidden"); return; }
    const f = S.stations[0], to = S.tutorialTo;
    if (!f || !to) { h.classList.add("hidden"); return; }
    const v = RC.R.view();
    const x = v.ox + (f.x + 0.5) * v.z, y = v.oy + (f.y + 0.5) * v.z;
    h.classList.remove("hidden");
    const hand = h.querySelector(".hint-hand");
    hand.style.left = (x - 17) + "px"; hand.style.top = (y - 17) + "px";
    const tip = $("#hintTip");
    const tw = tip.offsetWidth || 160;
    const tx = Math.max(tw / 2 + 6, Math.min(window.innerWidth - tw / 2 - 6, x));
    tip.style.left = tx + "px"; tip.style.top = (y - 34) + "px";
  }

  function buildLegend() {
    const box = $("#panelLegend");
    if (!box) return;
    box.innerHTML = RC.CARGO_KEYS.map((k) => '<span><img src="' + RC_ASSETS["cargo_" + k] + '">' + RC.CARGO[k].name + "</span>").join("");
  }

  // ── 입력 ──────────────────────────────────────────────
  function evPos(e) {
    const r = $("#cv").getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  }

  function onDown(e) {
    if (!playing || S.status !== "play" || S.paused) return;
    if (e.button != null && e.button !== 0 && e.button !== -1 && e.pointerType === "mouse") return;
    RC.Audio.unlock();
    const p = evPos(e);
    pointer = { down: true, moved: false, sx: p.x, sy: p.y, id: e.pointerId, t: performance.now(), tile: -1 };
    const i = G.tileAt(p.x, p.y);
    if (i < 0) return;
    pointer.tile = i;
    try { $("#cv").setPointerCapture(e.pointerId); } catch (err) {}
    if (G.startDrag(i)) {
      if (S.tool === "remove") S.drag.remove = true;
    } else {
      pointer.tap = i;
    }
    RC.R.draw(0);
  }

  function onMove(e) {
    if (!playing) return;
    const p = evPos(e);
    if (pointer.down) {
      if (Math.abs(p.x - pointer.sx) + Math.abs(p.y - pointer.sy) > 7) pointer.moved = true;
      const i = G.tileAt(p.x, p.y);
      if (i >= 0 && S.drag) { G.extendDrag(i); }
    }
    const v = RC.R.view();
    pointer.hx = (p.x - v.ox) / v.z; pointer.hy = (p.y - v.oy) / v.z;
  }

  function onUp(e) {
    if (!playing) return;
    const p = evPos(e);
    if (S.drag) {
      const built = G.endDrag();
      if (built && hintOn && S.drag === null && !S.tutorial) {
        hintOn = false;
      }
      if (built && curOpts.tutorial) { save.tipSeen = true; writeSave(); S.tutorial = false; hintOn = false; }
      if (!built && !pointer.moved && pointer.tile >= 0) G.tapTile(pointer.tile);
    } else if (!pointer.moved) {
      const i = G.tileAt(p.x, p.y);
      if (i >= 0) G.tapTile(i);
    }
    pointer.down = false;
    updateHUD(true);
  }

  function wire() {
    const cv = $("#cv");
    cv.addEventListener("pointerdown", onDown);
    cv.addEventListener("pointermove", onMove);
    cv.addEventListener("pointerup", onUp);
    cv.addEventListener("pointercancel", () => { pointer.down = false; S.drag = null; });
    cv.addEventListener("contextmenu", (e) => e.preventDefault());

    $("#btnBuild").onclick = () => { G.setTool("build"); $("#btnBuild").classList.add("on"); $("#btnRemove").classList.remove("on"); RC.Audio.play("click"); };
    $("#btnRemove").onclick = () => { G.setTool("remove"); $("#btnRemove").classList.add("on"); $("#btnBuild").classList.remove("on"); RC.Audio.play("click"); toast("철거할 선로를 탭하거나 드래그하세요", "info"); };
    $("#btnTrain").onclick = () => { G.buyTrain(); bump("trainsMax", S.trains.length, "max"); checkAch(true); updateHUD(true); };
    $("#btnWagon").onclick = () => { G.buyWagon(); bump("wagons", S.wagonLv, "max"); checkAch(true); updateHUD(true); };
    $("#pBtnTrain").onclick = () => { G.buyTrain(); bump("trainsMax", S.trains.length, "max"); checkAch(true); updateHUD(true); };
    $("#pBtnWagon").onclick = () => { G.buyWagon(); bump("wagons", S.wagonLv, "max"); checkAch(true); updateHUD(true); };
    $("#scClose").onclick = () => { S.selectedStation = -1; $("#stationCard").classList.add("hidden"); };
    $("#tcClose").onclick = () => { S.selectedTrain = null; $("#trainCard").classList.add("hidden"); };
    $("#tcHold").onclick = () => {
      const tr = G.findTrain(S.selectedTrain);
      if (!tr) return;
      tr.hold = !tr.hold; tr.showInfo = 3;
      RC.Audio.play("brake"); tcSig = ""; updateHUD(true);
    };
    $("#tcExpress").onclick = () => {
      if (!S.selectedTrain) return;
      if (G.upgradeExpress(S.selectedTrain)) bump("express", 1);
      checkAch(true); tcSig = ""; updateHUD(true);
    };
    $("#tcWagon").onclick = () => {
      if (!S.selectedTrain) return;
      G.upgradeTrainWagon(S.selectedTrain);
      tcSig = ""; updateHUD(true);
    };
    $("#scUp").onclick = () => { if (S.selectedStation >= 0) { G.upgradeStation(S.selectedStation); bump("capMax", S.stations[S.selectedStation].cap, "max"); checkAch(true); updateHUD(true); } };
    $("#scSw").onclick = () => { if (S.selectedStation >= 0) { G.cycleJunction(S.stations[S.selectedStation].tile); updateHUD(true); } };
    $("#psUp").onclick = () => { if (S.selectedStation >= 0) { G.upgradeStation(S.selectedStation); bump("capMax", S.stations[S.selectedStation].cap, "max"); checkAch(true); updateHUD(true); } };
    $("#btnPauseTop").onclick = () => { RC.Audio.play("click"); openPause(); };
    $("#btnMenu").onclick = () => { RC.Audio.play("click"); openPause(); };
    $("#btnSpeed").onclick = () => {
      S.speed = S.speed === 1 ? 2 : 1; S.paused = false; RC.Audio.play("click"); updateHUD(true);
    };
    $("#btnPauseClose").onclick = closePause;
    $("#btnResume").onclick = closePause;
    $("#btnRestart").onclick = () => { closePause(); beginPlay(); };
    $("#btnToMap").onclick = () => { S.paused = false; showMap(); };
    $("#btnPauseSound").onclick = () => { RC.Audio.setMuted(!RC.Audio.isMuted()); $("#btnPauseSound").textContent = RC.Audio.isMuted() ? "소리 꺼짐" : "소리 켜짐"; };
    $("#btnPauseMusic").onclick = () => { RC.Audio.setMusic(!RC.Audio.isMusic()); $("#btnPauseMusic").textContent = RC.Audio.isMusic() ? "음악 켜짐" : "음악 꺼짐"; };
    $("#btnPauseHelp").onclick = () => openHelp();
    $("#btnHelpClose").onclick = () => { if (playing) { S.paused = true; show("scrPause"); } else show("scrTitle"); };

    $("#btnStart").onclick = () => { RC.Audio.unlock(); RC.Audio.play("click"); showMap(); };
    $("#btnContinue").onclick = () => resumeRun();
    $("#btnDropRun").onclick = () => {
      const b = $("#btnDropRun");
      if (b.classList.contains("arm")) {
        clearTimeout(dropArmT); b.classList.remove("arm"); b.textContent = "✕";
        dropRun(); toast("저장된 판을 지웠습니다", "info");
      } else {
        b.classList.add("arm"); b.textContent = "확인";
        clearTimeout(dropArmT);
        dropArmT = setTimeout(() => { b.classList.remove("arm"); b.textContent = "✕"; }, 3200);
      }
    };
    $("#btnMapBack").onclick = () => { show("scrTitle"); updateTitleMeta(); };
    $("#btnMapDaily").onclick = () => openDaily();
    $("#btnMapEndless").onclick = () => openEndless();
    $("#btnMapHelp").onclick = () => openHelp();
    $("#btnMapAch").onclick = () => openAch();
    $("#btnAchClose").onclick = () => {
      if (playing) { show("scrPause"); S.paused = true; }
      else if (!$("#scrMap").classList.contains("hidden")) show("scrMap");
      else { show("scrTitle"); updateTitleMeta(); }
    };
    $("#btnCodexTitle").onclick = () => { RC.Audio.unlock(); RC.Audio.play("click"); openCodex("cargo"); };
    $("#btnAchTitle").onclick = () => { RC.Audio.unlock(); RC.Audio.play("click"); openAch(); };
    $("#btnPauseCodex").onclick = () => openCodex(codexTab);
    $("#btnCodexClose").onclick = closeCodex;
    $$("#codexTabs button").forEach((b) => { b.onclick = () => { RC.Audio.play("click"); buildCodex(b.dataset.tab); }; });
    $$("#diffToggle button").forEach((b) => { b.onclick = () => { RC.Audio.play("click"); setDiff(b.dataset.d); }; });
    $("#btnDailyClose").onclick = () => showMap();
    $("#btnDailyStart").onclick = () => { RC.Audio.unlock(); startDaily(); };
    $("#btnEndlessClose").onclick = () => showMap();
    $("#btnEndlessStart").onclick = () => { RC.Audio.unlock(); startEndless(); };
    $("#btnDaily").onclick = () => openDaily();
    $("#btnEndless").onclick = () => openEndless();
    $("#btnRetry").onclick = () => { hideScreens(); beginPlay(); };
    $("#btnResultMap").onclick = () => showMap();
    $("#btnSoundTitle").onclick = () => {
      RC.Audio.unlock(); RC.Audio.setMuted(!RC.Audio.isMuted());
      $("#btnSoundTitle").textContent = RC.Audio.isMuted() ? "소리 꺼짐" : "소리 켜짐";
    };
    $("#pBtnHelp").onclick = () => openHelp();

    window.addEventListener("keydown", (e) => {
      if (!playing) return;
      if (e.code === "Space") { e.preventDefault(); G.togglePause(); updateHUD(true); }
      if (e.key === "1") { S.speed = 1; S.paused = false; }
      if (e.key === "2") { S.speed = 2; S.paused = false; }
      if (e.key === "b" || e.key === "B") $("#btnBuild").click();
      if (e.key === "x" || e.key === "X") $("#btnRemove").click();
      if (e.key === "Escape") {
        if (!$("#scrPause").classList.contains("hidden")) closePause();
        else if (!$("#scrHelp").classList.contains("hidden")) { S.paused = true; show("scrPause"); }
        else if (!$("#scrResult").classList.contains("hidden")) showMap();
        else openPause();
      }
      if (e.key === "r" || e.key === "R") beginPlay();
    });
    window.addEventListener("resize", () => { classify(); updateHint(); });
    window.addEventListener("orientationchange", () => setTimeout(() => { classify(); updateHint(); }, 220));
    // 탭을 닫거나 백그라운드로 보내기 직전에 현재 판을 남깁니다
    const flushRun = () => { if (playing && S.status === "play") saveRun(); };
    document.addEventListener("visibilitychange", () => { if (document.hidden) flushRun(); });
    window.addEventListener("pagehide", flushRun);
  }

  // ── 루프 ──────────────────────────────────────────────
  function frame(t) {
    const dt = Math.min(0.05, (t - (lastFrame || t)) / 1000);
    lastFrame = t;
    if (playing && S.status === "play" && !S.paused) G.update(dt);
    if (playing && S.status === "play") {
      autoT += dt;
      if (autoT >= 1.6) { autoT = 0; saveRun(); }
    }
    if (RC.R) RC.R.draw(dt);
    hudT += dt;
    if (playing && hudT > 0.1) { hudT = 0; updateHUD(false); updateHint(); }
    requestAnimationFrame(frame);
  }

  function boot() {
    loadSave();
    iconSet();
    RC.R.load(() => {
      RC.R.setup($("#cv"));
      iconSet();
      buildLegend();
      updateTitleMeta();
      window.RC.UI = { onEnd, toast, startStage, startEndless, startDaily, state: () => G.summary(), showMap,
        resumeRun, saveRun, readRun, dropRun, updateResume };
      $("#verLabel").textContent = RC.VERSION;
      $("#btnSoundTitle").textContent = RC.Audio.isMuted() ? "소리 꺼짐" : "소리 켜짐";
      classify();
      wire();
      show("");
      $("#scrTitle").classList.remove("hidden");
      requestAnimationFrame(frame);
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})(window.RC);

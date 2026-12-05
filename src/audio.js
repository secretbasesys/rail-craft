/* 레일 크래프트 — WebAudio 칩튠 (BGM 3무드 · 효과음) */
window.RC = window.RC || {};
(function (RC) {
  "use strict";
  let ctx = null, master = null, limiter = null, sfxBus = null, musBus = null;
  const chans = [];
  let cur = 0, muted = false, musicOn = true;
  try { muted = localStorage.getItem("rc_mute") === "1"; musicOn = localStorage.getItem("rc_music") !== "0"; } catch (e) {}

  const MASTER = 0.9, SFX_BUS = 1.05, MUS_BUS = 0.42;
  const SFX = {
    click: 1.1, tick: 1.0, hammer: 1.2, whistle: 1.0, chuff: 1.6, coin: 0.9, deliver: 1.0,
    combo: 0.95, error: 1.0, overflow: 1.15, horn: 0.85, sw: 0.9, brake: 0.9, win: 1.1, fail: 1.0, star: 1.0, buy: 1.0, meet: 0.9
  };
  let trim = 1;

  const MOODS = {
    day: { bpm: 104, root: 60, scale: [0, 2, 4, 7, 9], prog: [0, 5, 3, 4], lead: "triangle", bass: "square" },
    busy: { bpm: 120, root: 62, scale: [0, 2, 3, 7, 9], prog: [0, 3, 4, 4], lead: "square", bass: "triangle" },
    snow: { bpm: 88, root: 57, scale: [0, 2, 3, 5, 7, 10], prog: [0, 5, 2, 4], lead: "sine", bass: "triangle" }
  };
  let seqTimer = null, step = 0, mood = "day";
  const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);

  function ensure() {
    if (ctx) return ctx;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      master = ctx.createGain(); master.gain.value = muted ? 0 : MASTER;
      limiter = ctx.createWaveShaper();
      const N = 2048, curve = new Float32Array(N);
      for (let i = 0; i < N; i++) {
        const x = (i / (N - 1)) * 2 - 1, a = Math.abs(x);
        const y = (a <= 0.6 ? a : 0.6 + 0.4 * Math.tanh((a - 0.6) / 0.4)) * 0.95;
        curve[i] = x < 0 ? -y : y;
      }
      limiter.curve = curve; limiter.oversample = "2x";
      master.connect(limiter); limiter.connect(ctx.destination);
      sfxBus = ctx.createGain(); sfxBus.gain.value = SFX_BUS; sfxBus.connect(master);
      musBus = ctx.createGain(); musBus.gain.value = musicOn ? MUS_BUS : 0; musBus.connect(master);
      for (let i = 0; i < 2; i++) { const g = ctx.createGain(); g.gain.value = i === 0 ? 1 : 0.0001; g.connect(musBus); chans.push(g); }
      const dl = ctx.createDelay(0.5); dl.delayTime.value = 0.19;
      const fb = ctx.createGain(); fb.gain.value = 0.2; const wet = ctx.createGain(); wet.gain.value = 0.18;
      dl.connect(fb); fb.connect(dl); dl.connect(wet); wet.connect(master);
      RC.A = { rev: dl };
    } catch (e) { ctx = null; }
    return ctx;
  }

  function tone(freq, dur, type, vol, slide, dest, when, glide) {
    const c = ensure(); if (!c) return;
    if (c.state === "suspended") c.resume();
    const t0 = when == null ? c.currentTime : when;
    const k = dest && chans.indexOf(dest) >= 0 ? 1 : trim;
    const o = c.createOscillator(), g = c.createGain();
    o.type = type || "triangle";
    o.frequency.setValueAtTime(Math.max(20, freq), t0);
    if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(20, freq * slide), t0 + dur);
    if (glide) o.frequency.linearRampToValueAtTime(Math.max(20, glide), t0 + dur);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0002, (vol || 0.15) * k), t0 + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    o.connect(g); g.connect(dest || sfxBus);
    o.start(t0); o.stop(t0 + dur + 0.03);
  }

  function noise(dur, vol, dest, when, filterFreq, type) {
    const c = ensure(); if (!c) return;
    if (c.state === "suspended") c.resume();
    const t0 = when == null ? c.currentTime : when;
    const k = dest && chans.indexOf(dest) >= 0 ? 1 : trim;
    const len = Math.max(1, Math.floor(c.sampleRate * dur));
    const buf = c.createBuffer(1, len, c.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len);
    const src = c.createBufferSource(); src.buffer = buf;
    const fl = c.createBiquadFilter(); fl.type = type || "bandpass";
    fl.frequency.value = filterFreq || 1400; fl.Q.value = 0.9;
    const g = c.createGain(); g.gain.setValueAtTime((vol || 0.1) * k, t0);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    src.connect(fl); fl.connect(g); g.connect(dest || sfxBus);
    src.start(t0); src.stop(t0 + dur + 0.02);
  }

  const S = {
    click() { tone(760, 0.05, "square", 0.09, 0.7); },
    tick() { noise(0.035, 0.10, null, null, 2600); tone(1480, 0.03, "square", 0.05, 0.6); },
    hammer() { noise(0.06, 0.26, null, null, 900); tone(220, 0.07, "square", 0.10, 0.5); },
    chuff() { noise(0.12, 0.09, null, null, 520, "lowpass"); },
    whistle() { tone(660, 0.18, "sawtooth", 0.11, 1.1); tone(880, 0.22, "sawtooth", 0.07, 1.12, null, null, 990); },
    horn() { tone(392, 0.3, "sawtooth", 0.09, 0.98); tone(494, 0.34, "sawtooth", 0.06, 0.98); },
    coin() { tone(1180, 0.06, "square", 0.11); tone(1560, 0.10, "square", 0.10, null, null, null, 1560); },
    deliver() { tone(880, 0.07, "triangle", 0.12); tone(1320, 0.12, "triangle", 0.11, null, null, null, 1320); tone(1760, 0.16, "triangle", 0.07, null, null, null, 1760); },
    combo() { tone(1046, 0.06, "square", 0.09); tone(1318, 0.06, "square", 0.09, null, null, null, 1318); tone(1568, 0.14, "square", 0.10, null, null, null, 1568); },
    error() { tone(220, 0.14, "square", 0.12, 0.6); tone(160, 0.16, "square", 0.10, 0.6); },
    overflow() { tone(330, 0.1, "sawtooth", 0.10, 0.5); tone(247, 0.16, "sawtooth", 0.09, 0.5); noise(0.2, 0.12, null, null, 400, "lowpass"); },
    sw() { noise(0.04, 0.14, null, null, 1800); tone(520, 0.05, "square", 0.07, 0.8); },
    brake() { noise(0.25, 0.10, null, null, 3200, "highpass"); tone(300, 0.18, "sawtooth", 0.05, 0.7); },
    meet() { tone(mtof(70), 0.2, "triangle", 0.09, null); },
    buy() { tone(660, 0.06, "triangle", 0.1); tone(990, 0.1, "triangle", 0.09); },
    star() { [784, 988, 1175, 1568].forEach((f, i) => tone(f, 0.18, "triangle", 0.1, null, null, ctxNow() + i * 0.09)); },
    win() { [523, 659, 784, 1046, 1318].forEach((f, i) => tone(f, 0.22, "square", 0.09, null, null, ctxNow() + i * 0.1)); },
    fail() { [392, 349, 294, 247].forEach((f, i) => tone(f, 0.24, "triangle", 0.09, null, null, ctxNow() + i * 0.12)); }
  };

  function note(m, dur, type, vol, when) {
    const c = ensure(); if (!c) return;
    const t0 = when == null ? c.currentTime : when;
    const ch = chans[cur];
    tone(mtof(m), dur, type, vol, null, ch, t0);
  }

  function ctxNow() { return ctx ? ctx.currentTime : 0; }

  function play(name) {
    if (muted) return;
    const c = ensure(); if (!c) return;
    trim = SFX[name] || 1;
    if (S[name]) S[name]();
    trim = 1;
  }

  // ── 시퀀서 ──────────────────────────────────────────────
  function startMusic() {
    if (seqTimer) return;
    const c0 = ensure(); if (c0) { /* 첫 채널은 바로 들리게 */ const a = chans[cur]; if (a) a.gain.value = 1; }
    const c = ensure(); if (!c) return;
    if (c.state === "suspended") c.resume();
    let next = c.currentTime + 0.1;
    const moodDef = () => MOODS[mood] || MOODS.day;
    seqTimer = setInterval(() => {
      if (!ctx) return;
      const m = moodDef();
      const spb = 60 / m.bpm / 2; // 8분음표
      while (next < ctx.currentTime + 0.35) {
        scheduleStep(step, next, m);
        step = (step + 1) % 64;
        next += spb;
      }
    }, 70);
  }

  function scheduleStep(s, t, m) {
    const ch = chans[cur];
    const bar = Math.floor(s / 8) % 4;
    const deg = m.prog[bar];
    const sc = m.scale;
    const root = m.root + sc[deg % sc.length] + (deg >= sc.length ? 12 : 0);
    // 베이스 — 마디 첫·넷째 박
    if (s % 8 === 0) tone(mtof(root - 24), 0.34, m.bass, 0.21, null, ch, t);
    if (s % 8 === 4) tone(mtof(root - 17), 0.22, m.bass, 0.10, null, ch, t);
    // 화음 (2·6)
    if (s % 8 === 2) {
      [0, 4, 7].forEach((iv, i) => tone(mtof(root - 12 + iv), 0.18, "triangle", 0.058, null, ch, t + i * 0.012));
    }
    // 리드 — 8분 음표 패턴, 가끔 쉼
    const pat = [0, 2, 4, 2, 7, 4, 2, 4, 0, 2, 4, 7, 9, 7, 4, 2];
    if (s % 2 === 0) {
      const idx = pat[(s / 2) % 16];
      if (!(s % 16 === 14 && bar === 3)) {
        const oct = s % 32 >= 16 ? 12 : 0;
        tone(mtof(m.root + 12 + sc[idx % sc.length] + (idx >= sc.length ? 12 : 0) + oct), 0.13, m.lead, 0.075, null, ch, t);
      }
    }
    // 스네어/하이햇
    if (s % 8 === 4) noise(0.06, 0.035, ch, t, 2400);
    if (s % 2 === 0 && m === MOODS.busy) noise(0.02, 0.015, ch, t, 6000, "highpass");
  }

  function setMood(m) {
    if (!MOODS[m]) return;
    if (mood === m) return;
    mood = m;
    if (!ctx) return;
    const a = chans[cur], b = chans[1 - cur];
    const now = ctx.currentTime;
    a.gain.cancelScheduledValues(now); b.gain.cancelScheduledValues(now);
    a.gain.setValueAtTime(Math.max(0.0001, a.gain.value), now);
    b.gain.setValueAtTime(0.0001, now);
    a.gain.exponentialRampToValueAtTime(0.0001, now + 0.7);
    b.gain.exponentialRampToValueAtTime(1, now + 0.7);
    cur = 1 - cur;
    step = 0;
  }

  function setMuted(v) {
    muted = v;
    try { localStorage.setItem("rc_mute", v ? "1" : "0"); } catch (e) {}
    if (master) master.gain.value = v ? 0 : MASTER;
  }
  function setMusic(v) {
    musicOn = v;
    try { localStorage.setItem("rc_music", v ? "1" : "0"); } catch (e) {}
    if (musBus) musBus.gain.value = v ? MUS_BUS : 0;
    if (v && !seqTimer) startMusic();
  }
  function unlock() { const c = ensure(); if (c && c.state === "suspended") c.resume(); if (musicOn) startMusic(); }

  RC.Audio = { play, unlock, setMood, setMuted, setMusic, isMuted: () => muted, isMusic: () => musicOn, startMusic,
    debug: { ctx: () => ctx, master: () => master, mus: () => musBus, sfx: () => sfxBus, setTrim: (k) => { trim = k; } } };
})(window.RC);

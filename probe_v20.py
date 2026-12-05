"""레일 크래프트 v2.0 — 자동 저장/이어하기 복원 + 오늘의 노선·무한 배차 기록 검증"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

URL = "file:///workspace/work/rail-craft/index.html"
OUT = "/workspace/work/rail-craft/shots"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"
fails, oks = [], []


def check(name, cond, detail=""):
    (oks if cond else fails).append(name if cond else name + " :: " + str(detail))


DETAIL = """() => { const S = RC.G.S; const r2 = (v) => Math.round(v * 100) / 100; return {
  mode: S.mode, status: S.status, delivered: S.delivered, lost: S.lost, money: S.money,
  time: S.time, elapsed: S.elapsed, limit: S.limit, earned: S.stats.earned, spent: S.stats.spent,
  combo: S.combo, comboMul: S.comboMul, capacity: S.capacity, wagonLv: S.wagonLv,
  trainCost: S.trainCost, wagonCost: S.wagonCost, lostLimit: S.lostLimit,
  rush: S.rush ? { st: S.rush.st, kind: S.rush.kind, got: S.rush.got, left: r2(S.rush.left), need: S.rush.need } : null,
  rushDone: S.rushDone, rushT: r2(S.rushT), firstPay: S.firstPay || 0,
  tiles: S.tiles.map((t) => [t.dirs, t.pref || 0, t.st == null ? -1 : t.st]),
  stations: S.stations.map((s) => ({ n: s.name, cap: s.cap, out: s.out.length, lost: s.lost || 0,
    cap2: s.type, inbound: JSON.stringify(s.inbound), cargo: s.out.map((c) => c.kind + ">" + c.dest).join(",") })),
  trains: S.trains.map((t) => ({ id: t.id, num: t.num, state: t.state, express: t.express, extraCap: t.extraCap,
    cargo: t.cargo.map((c) => c.kind + ">" + c.dest + "<" + c.from).join(","), path: t.path.length, node: t.node,
    hold: t.hold, target: t.target, x: r2(t.x), y: r2(t.y), tx: t.tx, ty: t.ty }))
}; }"""


async def new_page(b, w, h, mobile=True):
    ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
    await pg.goto(URL)
    await pg.wait_for_timeout(900)
    return ctx, pg, errs


async def tile(pg, x, y):
    return await pg.evaluate("(() => { const v=RC.R.view(); return {x:v.ox+(%d+.5)*v.z, y:v.oy+(%d+.5)*v.z}; })()" % (x, y))


async def dragTiles(pg, pts, steps=10):
    a = await tile(pg, pts[0][0], pts[0][1])
    await pg.mouse.move(a["x"], a["y"])
    await pg.mouse.down()
    for p in pts[1:]:
        q = await tile(pg, p[0], p[1])
        await pg.mouse.move(q["x"], q["y"], steps=steps)
        await pg.wait_for_timeout(25)
    await pg.mouse.up()
    await pg.wait_for_timeout(220)


async def dragStations(pg, i, j):
    pts = await pg.evaluate(
        "() => { const a=RC.G.S.stations[%d], b=RC.G.S.stations[%d]; return [[a.x,a.y],[b.x,b.y]]; }" % (i, j))
    await dragTiles(pg, pts)


async def detail(pg):
    return await pg.evaluate(DETAIL)


async def save_state(pg):
    return await pg.evaluate("() => JSON.parse(localStorage.getItem('rc_run_v1')||'null')")


async def run_campaign_restore(b):
    ctx, pg, errs = await new_page(b, 390, 844)
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('rc_save_v1')||'{}'); s.tipSeen = true;
      localStorage.setItem('rc_save_v1', JSON.stringify(s)); }""")
    await pg.reload()
    await pg.wait_for_timeout(900)

    await pg.evaluate("() => RC.UI.startStage(4)")
    await pg.wait_for_timeout(400)
    name = await pg.evaluate("() => RC.G.S.def.name")
    await dragStations(pg, 0, 1)
    st = await pg.evaluate("() => RC.G.summary()")
    check(f"campaign {name} rails built", st["stats"]["rails"] >= 3, st["stats"])
    # 세 번째 역으로 한 줄 더 — 분기점 만들기
    nst = await pg.evaluate("() => RC.G.S.stations.length")
    if nst >= 3:
        await dragStations(pg, 0, 2)
    # 기존 선로 중간에서 세 번째 역으로 갈라 — 세 갈래 분기점
    if nst >= 3:
        s2 = await pg.evaluate("() => { const b=RC.G.S.stations[2]; return [b.x,b.y]; }")
        await dragTiles(pg, [[5, 1], s2])
    # 배차·개조·역 확장 (실제 게임 함수로)
    await pg.evaluate("""() => {
      const S = RC.G.S; S.money = 3000;
      RC.G.buyTrain();
      const ids = S.trains.map(t => t.id);
      RC.G.upgradeExpress(ids[0]);
      RC.G.upgradeTrainWagon(ids[0]);
      RC.G.upgradeTrainWagon(ids[1]);
      RC.G.upgradeStation(0);
      RC.G.upgradeStation(0);
    }""")
    # 분기 방향 지정
    jt = await pg.evaluate("""() => {
      const S = RC.G.S;
      for (let i = 0; i < S.tiles.length; i++) {
        if (RC.G.junctionDirs(S.tiles[i]).length >= 3) { const p = RC.G.cycleJunction(i); return { i: i, pref: p }; }
      }
      return null;
    }""")
    check(f"campaign {name} junction pref set", bool(jt and jt.get("pref")), jt)
    await pg.wait_for_timeout(5200)
    # 특송이 걸리도록 (4지역 이상)
    await pg.evaluate("""() => { const S = RC.G.S; S.rushT = 0; RC.G.update(0.05); }""")
    await pg.wait_for_timeout(200)
    rush = await pg.evaluate("() => RC.G.summary().rush")
    check(f"campaign {name} rush active", bool(rush), rush)
    if rush:
        await pg.evaluate("() => { RC.G.S.rush.got = 1; }")
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => RC.UI.saveRun()")
    snap = await save_state(pg)
    before = await detail(pg)
    await pg.screenshot(path=f"{OUT}/v20_before_reload_390.png")
    check(f"campaign {name} run saved", bool(snap and snap.get("v") == 2), snap and list(snap.keys()))

    # ── 새로고침 → 이어하기 카드 → 복원 ──
    await pg.reload()
    await pg.wait_for_timeout(1100)
    check(f"campaign {name} resume card visible", await pg.is_visible("#resumeCard"))
    rname = (await pg.text_content("#resumeName")) or ""
    rmeta = (await pg.text_content("#resumeMeta")) or ""
    check(f"campaign {name} resume name", name in rname, rname)
    check(f"campaign {name} resume meta", ("화물 " + str(before["delivered"])) in rmeta and "남은" in rmeta, rmeta)
    await pg.screenshot(path=f"{OUT}/v20_resume_card_390.png")
    await pg.click("#btnContinue")
    await pg.wait_for_timeout(500)
    after = await detail(pg)
    await pg.screenshot(path=f"{OUT}/v20_after_resume_390.png")

    check(f"campaign {name} resumed playing", await pg.is_visible("#hud") and not await pg.is_visible("#scrTitle"))
    check(f"campaign {name} tiles exact", after["tiles"] == before["tiles"],
          [i for i, (a, c) in enumerate(zip(before["tiles"], after["tiles"])) if a != c][:4])
    pref_b = [t[1] for t in before["tiles"]]
    pref_a = [t[1] for t in after["tiles"]]
    check(f"campaign {name} junction dirs exact", pref_b == pref_a and any(pref_b), [p for p in pref_b if p][:4])
    check(f"campaign {name} stations exact", after["stations"] == before["stations"],
          [(x, y) for x, y in zip(before["stations"], after["stations"]) if x != y][:2])
    check(f"campaign {name} station caps/inbound", [s["cap"] for s in after["stations"]] == [s["cap"] for s in before["stations"]]
          and [s["inbound"] for s in after["stations"]] == [s["inbound"] for s in before["stations"]])
    tb = before["trains"]
    ta = after["trains"]
    check(f"campaign {name} trains count", len(ta) == len(tb), (len(tb), len(ta)))
    check(f"campaign {name} trains express+extraCap", [(t["num"], t["express"], t["extraCap"]) for t in ta] == [(t["num"], t["express"], t["extraCap"]) for t in tb],
          [(t["num"], t["express"], t["extraCap"]) for t in ta])
    check(f"campaign {name} trains cargo", [t["cargo"] for t in ta] == [t["cargo"] for t in tb], [t["cargo"] for t in ta])
    check(f"campaign {name} trains target/hold/path", all(a["target"] == c["target"] and a["hold"] == c["hold"] and abs(a["path"] - c["path"]) <= 1 for a, c in zip(ta, tb)),
          [(t["target"], t["hold"], t["path"]) for t in ta])
    check(f"campaign {name} trains position", all(abs(a["x"] - c["x"]) < 1.2 and abs(a["y"] - c["y"]) < 1.2 for a, c in zip(ta, tb)),
          [(t["x"], t["y"]) for t in ta])
    check(f"campaign {name} money exact", after["money"] == before["money"], (before["money"], after["money"]))
    check(f"campaign {name} delivered/lost exact", (after["delivered"], after["lost"]) == (before["delivered"], before["lost"]),
          (before["delivered"], after["delivered"]))
    check(f"campaign {name} earned exact", after["earned"] == before["earned"], (before["earned"], after["earned"]))
    check(f"campaign {name} spent exact", after["spent"] == before["spent"], (before["spent"], after["spent"]))
    check(f"campaign {name} elapsed within 1.5s", abs(after["elapsed"] - before["elapsed"]) <= 1.5,
          (before["elapsed"], after["elapsed"]))
    check(f"campaign {name} time within 1.5s", abs(after["time"] - before["time"]) <= 1.5, (before["time"], after["time"]))
    check(f"campaign {name} combo exact", (after["combo"], after["comboMul"]) == (before["combo"], before["comboMul"]),
          (before["combo"], after["combo"]))
    check(f"campaign {name} rush restored", (after["rush"] or {}).get("got") == 1 and after["rush"] and after["rush"]["st"] == before["rush"]["st"]
          and after["rush"]["kind"] == before["rush"]["kind"], (before["rush"], after["rush"]))
    check(f"campaign {name} economy identity", abs(after["money"] - (before["money"] + after["earned"] - after["earned"])) < 0.01)

    # 복원 뒤에도 실제로 게임이 굴러간다 (배달 증가 또는 시간 진행)
    t0 = await pg.evaluate("() => RC.G.summary().time")
    d0 = await pg.evaluate("() => RC.G.summary().delivered")
    await pg.wait_for_timeout(5000)
    t1 = await pg.evaluate("() => RC.G.summary().time")
    d1 = await pg.evaluate("() => RC.G.summary().delivered")
    check(f"campaign {name} keeps running after resume", t1 > t0 and d1 >= d0, (t0, t1, d0, d1))
    await pg.screenshot(path=f"{OUT}/v20_after_resume_play_390.png")

    # 이어하기 뒤에도 계속 저장 — 두 번째 새로고침
    b2 = await pg.evaluate("() => ({ d: RC.G.summary().delivered, t: RC.G.summary().time })")
    await pg.evaluate("() => RC.UI.saveRun()")
    await pg.reload()
    await pg.wait_for_timeout(1000)
    check(f"campaign {name} second reload shows save", await pg.is_visible("#resumeCard"))
    await pg.click("#btnContinue")
    await pg.wait_for_timeout(400)
    a2 = await pg.evaluate("() => ({ d: RC.G.summary().delivered, t: RC.G.summary().time })")
    check(f"campaign {name} second resume keeps progress", a2["d"] >= b2["d"] and a2["t"] >= b2["t"] - 1.2, (b2, a2))
    # 일시정지 화면에서 새로고침 → 이어하기
    await pg.evaluate("() => document.getElementById('btnPauseTop').click()")
    await pg.wait_for_timeout(300)
    await pg.reload()
    await pg.wait_for_timeout(1000)
    check(f"campaign {name} paused reload shows save", await pg.is_visible("#resumeCard"))
    await pg.click("#btnContinue")
    await pg.wait_for_timeout(400)
    check(f"campaign {name} resume after pause is playing",
          await pg.is_visible("#hud") and await pg.evaluate("() => RC.G.S.paused === false && RC.G.S.status === 'play'"))
    check(f"campaign {name} console clean", len(errs) == 0, errs[:4])
    await ctx.close()


async def unit_snapshot_restore(b):
    ctx, pg, errs = await new_page(b, 390, 844)
    await pg.evaluate("() => RC.UI.startStage(6)")
    await pg.wait_for_timeout(300)
    await dragStations(pg, 0, 1)
    await pg.wait_for_timeout(2600)
    await pg.evaluate("""() => { const S = RC.G.S; S.money = 900; RC.G.buyTrain(); S.rushT = 0; RC.G.update(0.05); }""")
    r = await pg.evaluate("""() => {
      const S = RC.G.S, a = JSON.parse(JSON.stringify(RC.G.snapshot()));
      RC.G.restore(JSON.parse(JSON.stringify(a)));
      const b = RC.G.snapshot();
      delete a.at; delete b.at;
      return { same: JSON.stringify(a) === JSON.stringify(b), len: JSON.stringify(a).length, mode: RC.G.S.mode, status: RC.G.S.status };
    }""")
    check("unit snapshot→restore byte identical", r["same"], r)
    await ctx.close()


async def endless_restore(b):
    ctx, pg, errs = await new_page(b, 390, 844)
    await pg.evaluate("() => RC.UI.startEndless()")
    await pg.wait_for_timeout(400)
    await dragStations(pg, 0, 1)
    await pg.evaluate("""() => {
      const S = RC.G.S;
      for (let k = 0; k < 3; k++) { S.spawnT = 999; RC.G.update(0.05); }
      S.money = 1500; RC.G.buyTrain(); RC.G.buyWagon();
      S.rushT = 0; RC.G.update(0.05);
      S.lost = 4; S.delivered = 17; S.time = 96.5; S.elapsed = 96.5;
    }""")
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => RC.UI.saveRun()")
    before = await detail(pg)
    snap = await save_state(pg)
    check("endless saved", bool(snap) and len(snap["stations"]) == before["stations"].__len__())
    check("endless spawned stations in save", len(before["stations"]) >= 5, len(before["stations"]))
    await pg.reload()
    await pg.wait_for_timeout(1100)
    rname = (await pg.text_content("#resumeName")) or ""
    rmeta = (await pg.text_content("#resumeMeta")) or ""
    check("endless resume card", await pg.is_visible("#resumeCard") and rname == "무한 배차", (rname, rmeta))
    check("endless resume meta", "운송 17개" in rmeta and "경과" in rmeta, rmeta)
    await pg.click("#btnContinue")
    await pg.wait_for_timeout(600)
    after = await detail(pg)
    check("endless stations restored (names)", [s["n"] for s in after["stations"]] == [s["n"] for s in before["stations"]],
          [s["n"] for s in after["stations"]])
    check("endless tiles exact", after["tiles"] == before["tiles"])
    check("endless lost/delivered/money exact", (after["lost"], after["delivered"], after["money"]) == (before["lost"], before["delivered"], before["money"]),
          (after["lost"], after["delivered"], after["money"]))
    check("endless rush restored", after["rush"] and before["rush"] and after["rush"]["kind"] == before["rush"]["kind"]
          and abs(after["rush"]["left"] - before["rush"]["left"]) < 1.6, (before["rush"], after["rush"]))
    check("endless mode after resume", after["mode"] == "endless")
    check("endless console clean", len(errs) == 0, errs[:4])
    await ctx.close()

    # 날짜가 지난 오늘의 노선 저장은 이어하지 않음 (다른 세션에 심어 놓고 확인)
    ctx, pg, errs = await new_page(b, 390, 844)
    await pg.evaluate("() => RC.UI.startDaily()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => RC.UI.saveRun()")
    stale = await pg.evaluate("""() => { const r = JSON.parse(localStorage.getItem('rc_run_v1'));
      r.dayKey = '2026-01-01'; return JSON.stringify(r); }""")
    await ctx.close()
    ctx, pg, errs = await new_page(b, 390, 844)
    await pg.evaluate("(r) => localStorage.setItem('rc_run_v1', r)", stale)
    await pg.reload()
    await pg.wait_for_timeout(1000)
    check("stale daily run not resumed", not await pg.is_visible("#resumeCard"))
    check("stale daily run guarded", await pg.evaluate("() => RC.UI.readRun() === null"))
    await ctx.close()


async def daily_records(b):
    ctx, pg, errs = await new_page(b, 390, 844)
    await pg.evaluate("() => RC.UI.startDaily()")
    await pg.wait_for_timeout(400)
    goal = await pg.evaluate("() => RC.G.S.def.goal")
    day = await pg.evaluate("() => RC.dayKey()")
    await pg.evaluate("() => { const S = RC.G.S; S.delivered = S.def.goal; S.time = 103; S.stats.earned = 620; }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => RC.G.update(0.05)")
    await pg.wait_for_timeout(1600)
    check("daily ended", await pg.evaluate("() => RC.G.summary().status") == "won")
    rec = await pg.evaluate("() => (JSON.parse(localStorage.getItem('rc_save_v1')||'{}').daily||{})[RC.dayKey()]")
    check("daily record saved", bool(rec) and rec.get("clear") == 1 and rec.get("best") == goal and rec.get("time", 0) > 0, rec)
    check("daily run cleared after end", (await pg.evaluate("() => localStorage.getItem('rc_run_v1')")) is None)
    # 기록 화면
    await pg.evaluate("() => RC.UI.showMap()")
    await pg.wait_for_timeout(250)
    await pg.click("#btnMapDaily")
    await pg.wait_for_timeout(350)
    rows = await pg.evaluate("() => Array.from(document.querySelectorAll('#dailyRecs .rec-row')).map(r=>r.textContent)")
    check("daily record row shown", len(rows) >= 1 and "오늘" in rows[0] and "완주" in rows[0], rows)
    check("daily record row number", str(goal) in rows[0], rows)
    dt = (await pg.text_content("#dailyTime")) or ""
    check("daily best time shown", dt not in ("—", ""), dt)
    lay = await pg.evaluate("""() => { const e = document.getElementById('scrDaily'); const p = e.querySelector('.sheet-panel');
      const r = p.getBoundingClientRect(); return { sw: document.documentElement.scrollWidth, iw: window.innerWidth,
      l: r.left, rr: r.right, top: r.top, bot: r.bottom, vh: window.innerHeight }; }""")
    check("daily sheet in viewport", lay["sw"] <= lay["iw"] + 1 and lay["l"] >= -1 and lay["rr"] <= lay["iw"] + 1 and lay["bot"] <= lay["vh"] + 1, lay)
    await pg.screenshot(path=f"{OUT}/v20_daily_records_390.png")
    check("daily console clean", len(errs) == 0, errs[:4])
    await ctx.close()


async def endless_records(b):
    ctx, pg, errs = await new_page(b, 390, 844)
    await pg.evaluate("() => RC.UI.startEndless()")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const S = RC.G.S; S.delivered = 37; S.time = 210; S.stats.earned = 1200; }")
    await pg.evaluate("() => { const S = RC.G.S; S.lost = S.lostLimit; RC.G.update(0.05); }")
    await pg.wait_for_timeout(1500)
    log = await pg.evaluate("() => JSON.parse(localStorage.getItem('rc_save_v1')||'{}').endlessLog")
    bestT = await pg.evaluate("() => JSON.parse(localStorage.getItem('rc_save_v1')||'{}').endlessBestT")
    check("endless log saved", bool(log) and log[0]["n"] == 37 and log[0]["t"] >= 200, log)
    check("endless best time saved", bestT >= 200, bestT)
    await pg.evaluate("() => RC.UI.showMap()")
    await pg.wait_for_timeout(250)
    await pg.click("#btnMapEndless")
    await pg.wait_for_timeout(350)
    rows = await pg.evaluate("() => Array.from(document.querySelectorAll('#endlessRecs .rec-row')).map(r=>r.textContent)")
    check("endless record row", len(rows) >= 1 and "37" in rows[0] and "3:3" in rows[0], rows)
    bt = (await pg.text_content("#endlessBestT")) or ""
    check("endless best time chip", bt.startswith("3:3"), bt)
    await pg.screenshot(path=f"{OUT}/v20_endless_records_390.png")
    check("endless console clean", len(errs) == 0, errs[:4])
    await ctx.close()


async def layout_5(b):
    seed = {"stars": {"0": 1}, "endlessBest": 37, "endlessBestT": 210, "endlessPlays": 4,
            "endlessLog": [{"d": "2026-12-06", "n": 37, "t": 210}, {"d": "2026-12-05", "n": 21, "t": 146},
                           {"d": "2026-12-04", "n": 8, "t": 71}, {"d": "2026-12-03", "n": 28, "t": 189},
                           {"d": "2026-12-02", "n": 12, "t": 96}],
            "daily": {"2026-12-06": {"best": 21, "plays": 3, "clear": 1, "time": 92, "last": 190},
                      "2026-12-05": {"best": 18, "plays": 2, "clear": 1, "time": 118, "last": 190},
                      "2026-12-04": {"best": 9, "plays": 1, "last": 190}},
            "total": {"codex": 1}}
    for (w, h, tag) in [(320, 568, "320"), (360, 640, "360"), (390, 844, "390"), (768, 1024, "768"), (1280, 800, "1280")]:
        ctx, pg, errs = await new_page(b, w, h, mobile=w < 600)
        await pg.evaluate("""(s) => { const cur = JSON.parse(localStorage.getItem('rc_save_v1')||'{}');
          localStorage.setItem('rc_save_v1', JSON.stringify(Object.assign(cur, s))); }""", seed)
        await pg.reload()
        await pg.wait_for_timeout(900)
        await pg.click("#btnStart")
        await pg.wait_for_timeout(250)
        await pg.click("#btnMapDaily")
        await pg.wait_for_timeout(350)
        d = await pg.evaluate("""() => {
          const scr = document.getElementById('scrDaily');
          const rows = Array.from(document.querySelectorAll('#dailyRecs .rec-row'));
          const stats = Array.from(scr.querySelectorAll('.daily-rec>div'));
          const box = (e) => { const r = e.getBoundingClientRect(); return {l:r.left,r:r.right,t:r.top,b:r.bottom,w:r.width}; };
          const ov = []; for (let i=0;i<rows.length;i++) for (let j=i+1;j<rows.length;j++) {
            const a = box(rows[i]), c = box(rows[j]); if (a.b > c.t + 1 && c.b > a.t + 1) ov.push([i,j]); }
          return { sw: document.documentElement.scrollWidth, iw: window.innerWidth,
            panel: box(scr.querySelector('.sheet-panel')),
            rowOverflow: rows.filter(r => r.scrollWidth > r.clientWidth + 1).length,
            statWrap: stats.filter(e => { const b = e.querySelector('b'), sp = e.querySelector('span');
              return b.scrollWidth > b.clientWidth + 1 || sp.scrollWidth > sp.clientWidth + 1 || e.getBoundingClientRect().height > 70; }).length,
            ov: ov, rows: rows.length };
        }""")
        check(f"daily {tag} no page overflow", d["sw"] <= d["iw"] + 1, (d["sw"], d["iw"]))
        check(f"daily {tag} panel inside", d["panel"]["l"] >= -1 and d["panel"]["r"] <= d["iw"] + 1, d["panel"])
        check(f"daily {tag} rows no clip", d["rowOverflow"] == 0, d)
        check(f"daily {tag} rows no overlap", len(d["ov"]) == 0, d["ov"])
        check(f"daily {tag} stat boxes one line", d["statWrap"] == 0, d)
        await pg.screenshot(path=f"{OUT}/v20_records_daily_{tag}.png")
        await pg.click("#btnDailyClose")
        await pg.wait_for_timeout(200)
        await pg.click("#btnMapEndless")
        await pg.wait_for_timeout(350)
        e = await pg.evaluate("""() => {
          const scr = document.getElementById('scrEndless');
          const body = scr.querySelector('.endless-body');
          const rows = Array.from(document.querySelectorAll('#endlessRecs .rec-row'));
          const btn = document.getElementById('btnEndlessStart');
          const box = (x) => { const r = x.getBoundingClientRect(); return {l:r.left,r:r.right,t:r.top,b:r.bottom}; };
          const ov = []; for (let i=0;i<rows.length;i++) for (let j=i+1;j<rows.length;j++) {
            const a = box(rows[i]), c = box(rows[j]); if (a.b > c.t + 1 && c.b > a.t + 1) ov.push([i,j]); }
          return { sw: document.documentElement.scrollWidth, iw: window.innerWidth,
            panel: box(scr.querySelector('.sheet-panel')),
            rows: rows.length, ov: ov,
            rowOverflow: rows.filter(r => r.scrollWidth > r.clientWidth + 1).length,
            lastRowAboveBtn: rows.length ? box(rows[rows.length-1]).b <= box(btn).t + 1 : true,
            btnInBody: box(btn).t >= box(body).t - 1 && box(btn).b <= box(body).b + 1,
            bodyScroll: body.scrollHeight > body.clientHeight + 2 };
        }""")
        check(f"endless {tag} no page overflow", e["sw"] <= e["iw"] + 1, (e["sw"], e["iw"]))
        check(f"endless {tag} panel inside", e["panel"]["l"] >= -1 and e["panel"]["r"] <= e["iw"] + 1, e["panel"])
        check(f"endless {tag} rows no clip", e["rowOverflow"] == 0, e)
        check(f"endless {tag} rows no overlap", len(e["ov"]) == 0, e["ov"])
        check(f"endless {tag} rows above button", e["lastRowAboveBtn"], e)
        check(f"endless {tag} start button visible", e["btnInBody"], e)
        check(f"endless {tag} panel fits height", e["bodyScroll"] is False, e)
        await pg.screenshot(path=f"{OUT}/v20_records_endless_{tag}.png")
        check(f"records {tag} console clean", len(errs) == 0, errs[:4])
        await ctx.close()


async def resume_card_layout(b):
    for (w, h, tag) in [(320, 568, "320"), (360, 640, "360"), (390, 844, "390"), (768, 1024, "768"), (1280, 800, "1280"), (844, 390, "wide")]:
        ctx, pg, errs = await new_page(b, w, h, mobile=(w < 600 and h > w))
        await pg.evaluate("() => RC.UI.startStage(2)")
        await pg.wait_for_timeout(2400)
        await pg.evaluate("() => { const S = RC.G.S; S.money = 1500; RC.G.buyTrain(); }")
        await dragStations(pg, 0, 1)
        await pg.wait_for_timeout(2400)
        await pg.evaluate("() => RC.UI.saveRun()")
        await pg.reload()
        await pg.wait_for_timeout(1000)
        d = await pg.evaluate("""() => {
          const c = document.getElementById('resumeCard'), w = document.querySelector('.title-wrap');
          const cb = c.getBoundingClientRect(), wb = w.getBoundingClientRect();
          const nm = document.getElementById('resumeName'), mt = document.getElementById('resumeMeta');
          const btn = document.getElementById('btnContinue'), x = document.getElementById('btnDropRun');
          const bb = btn.getBoundingClientRect(), xb = x.getBoundingClientRect(), cb2 = c.getBoundingClientRect();
          return { vis: !c.classList.contains('hidden'), sw: document.documentElement.scrollWidth, iw: window.innerWidth,
            inside: cb.left >= wb.left - 1 && cb.right <= wb.right + 1,
            nameClip: nm.scrollWidth > nm.clientWidth + 1, metaClip: mt.scrollWidth > mt.clientWidth + 1,
            btnIn: bb.right <= cb2.right + 1 && bb.left >= cb2.left - 1, xIn: xb.right <= cb2.right + 1,
            overlap: bb.right > xb.left + 1, h: cb.height, top: cb.top, bot: cb.bottom, vh: window.innerHeight };
        }""")
        check(f"resume {tag} card visible", d["vis"])
        check(f"resume {tag} no page overflow", d["sw"] <= d["iw"] + 1, (d["sw"], d["iw"]))
        check(f"resume {tag} card inside title", d["inside"], d)
        check(f"resume {tag} text not clipped", not d["nameClip"] and not d["metaClip"], d)
        check(f"resume {tag} buttons inside", d["btnIn"] and d["xIn"] and not d["overlap"], d)
        check(f"resume {tag} card on screen", d["top"] >= -1 and d["bot"] <= d["vh"] + 1, d)
        await pg.screenshot(path=f"{OUT}/v20_resume_{tag}.png")
        # 저장 지우기: ✕ 두 번 → 카드 사라지고 저장 삭제
        await pg.click("#btnDropRun")
        await pg.wait_for_timeout(120)
        arm = await pg.evaluate("() => document.getElementById('btnDropRun').classList.contains('arm')")
        check(f"resume {tag} drop needs confirm", arm)
        await pg.click("#btnDropRun")
        await pg.wait_for_timeout(250)
        check(f"resume {tag} drop clears", (await pg.evaluate("() => localStorage.getItem('rc_run_v1')")) is None
              and not await pg.is_visible("#resumeCard"))
        check(f"resume {tag} console clean", len(errs) == 0, errs[:4])
        await ctx.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        await run_campaign_restore(b)
        await unit_snapshot_restore(b)
        await endless_restore(b)
        await daily_records(b)
        await endless_records(b)
        await layout_5(b)
        await resume_card_layout(b)
        await b.close()
    print("FAILS", len(fails))
    for f in fails:
        print(" -", f)
    print("OK", len(oks), "/", len(oks) + len(fails))


asyncio.run(main())

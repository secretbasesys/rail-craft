"""레일 크래프트 v1.9 — 5해상도 화면 다듬기 검증
도감 · 업적 · 지역 선택 · 열차 카드 · 결과창에서 글자 잘림·가로 넘침·요소 겹침·화면 이탈을 실측합니다.
"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT = open("/workspace/work/rail-craft/bot.js").read()
URL = "file:///workspace/work/rail-craft/index.html"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"
fails, oks = [], []
def check(n, c, d=""):
    (oks if c else fails).append(n if c else n + " :: " + str(d))

MEASURE = """
(kinds) => {
  const bad = [];
  const rect = (el) => el.getBoundingClientRect();
  const cs = (el) => getComputedStyle(el);
  // 1) 넘치는 글자 (가로) — 자식이 부모 폭을 넘거나 scrollWidth가 더 큼
  document.querySelectorAll(kinds.join(',')).forEach((el) => {
    const r = rect(el);
    if (r.width < 2 || r.height < 2) return;
    if (cs(el).display === 'none') return;
    if (el.scrollWidth > el.clientWidth + 1 && cs(el).overflowX !== 'visible') {
      bad.push({ k: 'h-overflow', cls: el.className, txt: (el.textContent || '').trim().slice(0, 24), sw: el.scrollWidth, cw: el.clientWidth });
    }
  });
  // 2) 화면 밖으로 나간 요소
  document.querySelectorAll(kinds.join(',')).forEach((el) => {
    const r = rect(el);
    if (r.width < 2 || r.height < 2) return;
    if (r.right > innerWidth + 1 || r.left < -1 || r.bottom > innerHeight + 1 || r.top < -1) {
      bad.push({ k: 'offscreen', cls: el.className, txt: (el.textContent || '').trim().slice(0, 24), r: [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)] });
    }
  });
  return bad;
}
"""

OVERLAP = """
(sel) => {
  const els = [...document.querySelectorAll(sel)].filter((e) => e.getBoundingClientRect().width > 1);
  const out = [];
  for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) {
    const a = els[i].getBoundingClientRect(), b = els[j].getBoundingClientRect();
    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
    const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (w > 2 && h > 2) out.push([els[i].textContent.trim().slice(0, 12), els[j].textContent.trim().slice(0, 12), Math.round(w), Math.round(h)]);
  }
  return out;
}
"""

CLIPPED = """
(sel) => {
  const out = [];
  document.querySelectorAll(sel).forEach((el) => {
    const r = el.getBoundingClientRect();
    if (r.width < 2) return;
    if (el.scrollHeight > el.clientHeight + 1) out.push([el.textContent.trim().slice(0, 16), el.scrollHeight, el.clientHeight]);
  });
  return out;
}
"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        for (w, h, tag) in [(320, 568, "320"), (360, 640, "360"), (390, 844, "390"), (768, 1024, "768"), (1280, 800, "1280")]:
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=w < 900, has_touch=w < 900)
            pg = await ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append("C:" + m.text) if m.type == "error" else None)
            await pg.goto(URL); await pg.wait_for_timeout(800)
            await pg.evaluate("() => {" + BOT + "; return 1;}")

            # ── 도감 4탭
            await pg.click("#btnCodexTitle"); await pg.wait_for_timeout(250)
            for tab in ["cargo", "stations", "terrain", "gimmick"]:
                await pg.click(f"#codexTabs button[data-tab={tab}]"); await pg.wait_for_timeout(120)
                bad = await pg.evaluate(MEASURE, [".cx-row", ".cx-row b", ".cx-row p", ".cx-row span", ".cx-gim", ".cx-sw", "#codexBody"])
                check(f"{tag} codex {tab} no overflow", not [x for x in bad if x["k"] == "h-overflow"], [x for x in bad if x["k"] == "h-overflow"][:2])
                check(f"{tag} codex {tab} on screen", not [x for x in bad if x["k"] == "offscreen"], [x for x in bad if x["k"] == "offscreen"][:2])
                ov = await pg.evaluate(OVERLAP, "#codexBody .cx-row")
                check(f"{tag} codex {tab} rows not overlapping", not ov, ov[:2])
                clip = await pg.evaluate(CLIPPED, "#codexBody .cx-row p")
                check(f"{tag} codex {tab} desc not clipped", not clip, clip[:2])
            await pg.click("#btnCodexClose"); await pg.wait_for_timeout(200)

            # ── 업적
            await pg.click("#btnAchTitle"); await pg.wait_for_timeout(250)
            bad = await pg.evaluate(MEASURE, [".ach", ".ach .txt b", ".ach .txt p", ".ach .num", "#achBody", ".ach .bar"])
            check(f"{tag} ach no overflow", not [x for x in bad if x["k"] == "h-overflow"], [x for x in bad if x["k"] == "h-overflow"][:2])
            off = await pg.evaluate("""() => {
              const bad = [];
              document.querySelectorAll('.ach, .ach .txt b, .ach .txt p, .ach .num').forEach((el) => {
                const r = el.getBoundingClientRect();
                if (r.width < 2) return;
                if (r.right > innerWidth + 1 || r.left < -1) bad.push([el.className, el.textContent.trim().slice(0, 12), Math.round(r.left), Math.round(r.right)]);
              });
              return bad;
            }""")
            check(f"{tag} ach horizontally inside", not off, off[:2])
            ab = await pg.evaluate("() => { const b = document.getElementById('achBody'); return { sw: b.scrollWidth, cw: b.clientWidth, sh: b.scrollHeight, ch: b.clientHeight, n: document.querySelectorAll('.ach').length }; }")
            check(f"{tag} ach body no h-scroll", ab["sw"] <= ab["cw"] + 1, ab)
            check(f"{tag} ach list scrolls", ab["sh"] > ab["ch"] - 1, ab)
            ov = await pg.evaluate(OVERLAP, ".ach")
            check(f"{tag} ach rows not overlapping", not ov, ov[:2])
            clip = await pg.evaluate(CLIPPED, ".ach .txt p")
            check(f"{tag} ach desc not clipped", not clip, clip[:2])
            n = await pg.evaluate("() => document.querySelectorAll('.ach').length")
            check(f"{tag} ach 20 rows", n == 20, n)
            await pg.click("#btnAchClose"); await pg.wait_for_timeout(200)

            # ── 지역 선택
            await pg.click("#btnStart"); await pg.wait_for_timeout(300)
            bad = await pg.evaluate(MEASURE, [".stage-card", ".stage-card h3", ".stage-card p", ".stage-card .sc-no", ".stage-card .sc-go", ".stage-card .sc-lock", ".stage-grid"])
            check(f"{tag} map cards no overflow", not [x for x in bad if x["k"] == "h-overflow"], [x for x in bad if x["k"] == "h-overflow"][:2])
            # 지역 선택은 세로 스크롤 목록 — 가로 이탈만 봅니다
            off = await pg.evaluate("""() => {
              const bad = [];
              document.querySelectorAll('.stage-card, .stage-card h3, .stage-card p, .stage-card .sc-no').forEach((el) => {
                const r = el.getBoundingClientRect();
                if (r.width < 2) return;
                if (r.right > innerWidth + 1 || r.left < -1) bad.push([el.className, el.textContent.trim().slice(0, 12), Math.round(r.left), Math.round(r.right)]);
              });
              return bad;
            }""")
            check(f"{tag} map cards horizontally inside", not off, off[:2])
            grid = await pg.evaluate("() => { const g = document.getElementById('stageGrid'); return { sw: g.scrollWidth, cw: g.clientWidth, sh: g.scrollHeight, ch: g.clientHeight }; }")
            check(f"{tag} stage grid no h-scroll", grid["sw"] <= grid["cw"] + 1, grid)
            ov = await pg.evaluate(OVERLAP, ".stage-card h3, .stage-card p")
            check(f"{tag} map title/desc not overlapping", not ov, ov[:2])
            # 카드 안에서 글자가 카드 밖으로 나가지 않는지
            out = await pg.evaluate("""() => {
              const bad = [];
              document.querySelectorAll('.stage-card').forEach((c) => {
                const cr = c.getBoundingClientRect();
                c.querySelectorAll('h3,p,.sc-no,.sc-stars').forEach((e) => {
                  const r = e.getBoundingClientRect();
                  if (r.width < 1) return;
                  if (r.right > cr.right + 1 || r.bottom > cr.bottom + 1 || r.left < cr.left - 1) bad.push([e.className || e.tagName, e.textContent.trim().slice(0,12)]);
                });
              });
              return bad;
            }""")
            check(f"{tag} map text inside card", not out, out[:3])

            # ── 열차 카드 (실제 기차 탭)
            await pg.evaluate("() => document.querySelector('.stage-card').click()"); await pg.wait_for_timeout(400)
            await pg.evaluate("() => { const S = RC.G.S; S.trains[0].showInfo = 0; RC.G.S.selectedTrain = S.trains[0].id; }")
            await pg.evaluate("() => RC.G.tapTile(RC.G.idx(RC.G.S.trains[0].tx, RC.G.S.trains[0].ty))")
            await pg.wait_for_timeout(250)
            vis = await pg.is_visible("#trainCard")
            check(f"{tag} train card opens", vis)
            if vis:
                bad = await pg.evaluate(MEASURE, ["#trainCard", ".sc-actions.tc-actions", ".sc-actions.tc-actions button", "#tcRow"])
                check(f"{tag} train card no overflow", not [x for x in bad if x["k"] == "h-overflow"], [x for x in bad if x["k"] == "h-overflow"][:2])
                clip = await pg.evaluate(CLIPPED, ".sc-actions.tc-actions button")
                check(f"{tag} train buttons not clipped", not clip, clip[:2])
                ov = await pg.evaluate(OVERLAP, ".sc-actions.tc-actions button")
                check(f"{tag} train buttons not overlapping", not ov, ov[:2])
                # 카드 폭 안에 버튼이 다 들어가는지
                fit = await pg.evaluate("""() => {
                  const c = document.getElementById('trainCard').getBoundingClientRect();
                  const bs = [...document.querySelectorAll('.sc-actions.tc-actions button')].map((b) => b.getBoundingClientRect());
                  return bs.filter((r) => r.right > c.right + 1 || r.left < c.left - 1).length;
                }""")
                check(f"{tag} train buttons inside card", fit == 0, fit)

            # ── 결과창 (실제 봇 완주)
            await pg.evaluate("() => RC.UI.startStage(0, false)")
            await pg.wait_for_timeout(100)
            sm = await pg.evaluate("() => { RC.bot({steps: 6000}); return RC.G.summary(); }")
            await pg.wait_for_timeout(1400)
            vis = await pg.is_visible("#scrResult")
            check(f"{tag} result visible", vis)
            if vis:
                bad = await pg.evaluate(MEASURE, [".result-card", ".result-grid", ".result-grid b", ".result-grid span", "#resultTitle", "#resultNote", ".result-kicker"])
                check(f"{tag} result no overflow", not [x for x in bad if x["k"] == "h-overflow"], [x for x in bad if x["k"] == "h-overflow"][:2])
                check(f"{tag} result on screen", not [x for x in bad if x["k"] == "offscreen"], [x for x in bad if x["k"] == "offscreen"][:2])
                ov = await pg.evaluate(OVERLAP, ".result-grid > div")
                check(f"{tag} result cells not overlapping", not ov, ov[:2])
                fit = await pg.evaluate("""() => {
                  const c = document.querySelector('.result-card').getBoundingClientRect();
                  return [...document.querySelectorAll('.result-card .result-grid b, .result-card .result-grid span, .result-card button')]
                    .filter((e) => { const r = e.getBoundingClientRect(); return r.width > 1 && (r.right > c.right + 1 || r.left < c.left - 1); }).length;
                }""")
                check(f"{tag} result content inside card", fit == 0, fit)
                g = (await pg.text_content("#rGold")).strip()
                check(f"{tag} result gold > 0", int(g) > 0, g)
                check(f"{tag} intro card hidden at result", await pg.evaluate("() => document.getElementById('stageIntro').classList.contains('hidden') || getComputedStyle(document.getElementById('stageIntro')).display === 'none'"))
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_ui_{tag}.png")
            check(f"{tag} console clean", not errs, errs[:3])
            await ctx.close()
        await b.close()
    print("PASS", len(oks), "/", len(oks) + len(fails))
    for f in fails: print("FAIL", f)
asyncio.run(main())

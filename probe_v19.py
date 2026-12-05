"""레일 크래프트 v1.9 — 스테이지 소개 카드 ↔ 캔버스 라벨(목적지 말풍선·특송 배지·역 이름표·정지/비용 칩) 겹침 검증
렌더러가 이번 프레임에 실제로 그린 라벨 사각형(RC.R.debugLabels)과 소개 카드 사각형의 교집합이 0인지 확인합니다.
"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL = "file:///workspace/work/rail-craft/index.html"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"
fails, oks = [], []
def check(n, c, d=""):
    (oks if c else fails).append(n if c else n + " :: " + str(d))

def inter(a, b):
    w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    h = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return max(0, w) * max(0, h)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        for (w, h, tag) in [(320, 568, "320"), (360, 640, "360"), (390, 844, "390"), (768, 1024, "768"), (1280, 800, "1280"), (844, 390, "wide")]:
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=w < 600 and h > w, has_touch=w < 600)
            pg = await ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append("C:" + m.text) if m.type == "error" else None)
            await pg.goto(URL); await pg.wait_for_timeout(800)
            await pg.evaluate("""() => {
              const s = JSON.parse(localStorage.getItem('rc_save_v1') || '{}');
              s.tipSeen = true; localStorage.setItem('rc_save_v1', JSON.stringify(s));
            }""")
            await pg.reload(); await pg.wait_for_timeout(700)
            await pg.evaluate("() => RC.R.setDebugLabels(true)")
            for stage in [0, 3, 4, 7]:
                await pg.evaluate(f"() => RC.UI.startStage({stage}, false)")
                await pg.wait_for_timeout(180)
                # 최악 조건: 기차를 보드 위쪽 중앙으로 옮기고 목적지 말풍선을 띄웁니다
                await pg.evaluate("""() => {
                  const S = RC.G.S;
                  const tr = S.trains[0];
                  tr.x = 6.5; tr.y = 0.6; tr.showInfo = 99; tr.state = 'hold';
                  tr.cargo = [{ kind: 'wheat', dest: S.stations[1].id, from: S.stations[0].id }];
                  RC.R.draw(0.016);
                }""")
                r = await pg.evaluate("""() => {
                  const el = document.getElementById('stageIntro');
                  const ir = el.getBoundingClientRect();
                  return { intro: {x:ir.left,y:ir.top,w:ir.width,h:ir.height, hidden: el.classList.contains('hidden') || el.classList.contains('hide')},
                           block: RC.R.blockRect(), labels: (RC.R.debugLabels||[]).slice() };
                }""")
                ir = r["intro"]
                check(f"{tag} S{stage+1} intro visible", not ir["hidden"] and ir["w"] > 10, ir)
                check(f"{tag} S{stage+1} blockRect set", r["block"] is not None, r["block"])
                bad = [l for l in r["labels"] if inter(l, ir) > 0]
                check(f"{tag} S{stage+1} no label under intro", not bad, bad[:3])
                check(f"{tag} S{stage+1} labels drawn elsewhere", len(r["labels"]) > 0, len(r["labels"]))
                # 소개 카드가 사라진 뒤에는 말풍선이 다시 그려집니다
                await pg.wait_for_timeout(3200)
                r2 = await pg.evaluate("""() => { const tr = RC.G.S.trains[0]; tr.showInfo = 3; RC.R.draw(0.016);
                  return { labels: (RC.R.debugLabels || []).slice(), block: RC.R.blockRect(), tr: {x: tr.x, y: tr.y} }; }""")
                kinds = [l["kind"] for l in r2["labels"]]
                check(f"{tag} S{stage+1} block cleared", r2["block"] is None, r2["block"])
                check(f"{tag} S{stage+1} bubble back", "bubble" in kinds, kinds)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v19_intro_{tag}.png")
            check(f"{tag} console clean", not errs, errs[:3])
            await ctx.close()
        await b.close()
    print("PASS", len(oks), "/", len(oks) + len(fails))
    for f in fails: print("FAIL", f)
asyncio.run(main())

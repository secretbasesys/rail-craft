"""레일 크래프트 — v1.1 검증 (한도 확장·목표 바·스테이지 소개·레이아웃)"""
import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright

URL = "file:///workspace/work/rail-craft/index.html"
OUT = "/workspace/work/rail-craft/shots"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"
fails, oks = [], []

def check(n, c, d=""):
    (oks if c else fails).append(n if c else n + " :: " + str(d))

async def page(b, w, h, mobile=True):
    ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("PE:" + str(e)))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    return ctx, pg, errs

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        for (w, h, tag) in [(360, 640, "360"), (390, 844, "390"), (1280, 800, "1280")]:
            ctx, pg, errs = await page(b, w, h, w < 600)
            await pg.evaluate("() => RC.UI.startStage(4)"); await pg.wait_for_timeout(500)
            lay = await pg.evaluate("""() => {
              const R=(id)=>{const e=document.getElementById(id); if(!e||e.classList.contains('hidden')) return null; const r=e.getBoundingClientRect(); return {t:r.top,b:r.bottom};};
              return {hud:R('hud'), goal:R('goalBar'), board:R('stationBoard'), strip:R('trainStrip'), bar:R('bottomBar'), v:RC.R.view(), sw:document.documentElement.scrollWidth, iw:innerWidth};
            }""")
            check(f"{tag} no hscroll", lay["sw"] <= lay["iw"] + 1, (lay["sw"], lay["iw"]))
            if lay["goal"] and w < 600:
                check(f"{tag} goal below map", lay["goal"]["t"] >= lay["v"]["oy"] + lay["v"]["mh"] - 2, (lay["goal"], lay["v"]))
                check(f"{tag} board below goal", lay["board"]["t"] >= lay["goal"]["b"] - 1, (lay["board"], lay["goal"]))
                check(f"{tag} strip below board", lay["strip"]["t"] >= lay["board"]["b"] - 1, (lay["strip"], lay["board"]))
                check(f"{tag} bar below strip", lay["bar"]["t"] >= lay["strip"]["b"] - 2, (lay["bar"], lay["strip"]))
            check(f"{tag} intro card", await pg.is_visible("#stageIntro"))
            # 한도 확장
            await pg.evaluate("() => RC.UI.startStage(4)"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => { RC.G.S.money = 900; }")
            await pg.click(".sb-chip" if w < 600 else ".pst")
            await pg.wait_for_timeout(300)
            cap0 = await pg.evaluate("() => RC.G.S.stations[0].cap")
            if w < 600:
                await pg.click("#scUp")
            else:
                await pg.click("#psUp")
            await pg.wait_for_timeout(200)
            cap1 = await pg.evaluate("() => RC.G.S.stations[0].cap")
            check(f"{tag} cap upgrade", cap1 == cap0 + 1, (cap0, cap1))
            check(f"{tag} console", len(errs) == 0, errs[:4])
            await pg.screenshot(path=f"{OUT}/qa3_{tag}_upgrade.png")
            await ctx.close()
        print("FAILS", len(fails))
        for f in fails: print(" -", f)
        print("OK", len(oks))
        await b.close()

asyncio.run(main())

import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("/workspace/work/rail-craft/bot.js").read()
OUT="/workspace/work/rail-craft/shots"
async def page(b,w,h,mobile=None):
    mobile = (w<600 and h>w) if mobile is None else mobile
    ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(1000)
    await pg.evaluate("() => {"+BOT+"; return 1;}")
    return ctx, pg
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        # 390 기본 세트
        ctx, pg = await page(b,390,844)
        await pg.screenshot(path=f"{OUT}/v18_title_390.png")
        await pg.click("#btnStart"); await pg.wait_for_timeout(300)
        await pg.click("#diffToggle button[data-d=master]"); await pg.wait_for_timeout(200)
        await pg.screenshot(path=f"{OUT}/v18_map_master_390.png")
        await pg.click("#diffToggle button[data-d=normal]"); await pg.wait_for_timeout(150)
        await pg.screenshot(path=f"{OUT}/v18_map_normal_390.png")
        await pg.evaluate("() => RC.UI.startStage(3)"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => RC.bot({steps: 700})"); await pg.wait_for_timeout(1400)
        await pg.evaluate("() => { RC.G.S.money=3000; RC.G.buyTrain(); RC.G.buyTrain(); }")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => { const t=RC.G.S.trains[0]; RC.G.tapTile(RC.G.idx(t.tx,t.ty)); }")
        await pg.wait_for_timeout(200)
        await pg.evaluate("() => { RC.G.upgradeExpress(RC.G.S.trains[0].id); RC.G.upgradeTrainWagon(RC.G.S.trains[0].id); }")
        await pg.evaluate("() => { const S=RC.G.S; S.rush=null; S.rushT=0; RC.G.update(0.05); S.paused=false; }")
        await pg.wait_for_timeout(1200)
        st = await pg.evaluate("() => RC.G.summary()")
        print("game", json.dumps({k:st[k] for k in ("delivered","rush","money")}, ensure_ascii=False))
        await pg.screenshot(path=f"{OUT}/v18_game_390.png")
        await pg.evaluate("() => { const S=RC.G.S; S.paused=true; }")
        await pg.wait_for_timeout(200)
        await pg.screenshot(path=f"{OUT}/v18_traincard_390.png")
        # 도감 3탭
        await pg.evaluate("() => RC.UI.showMap()"); await pg.wait_for_timeout(200)
        await pg.click("#btnMapBack"); await pg.wait_for_timeout(200)
        await pg.click("#btnCodexTitle"); await pg.wait_for_timeout(300)
        for tab in ("cargo","stations","terrain","gimmick"):
            await pg.click(f"#codexTabs button[data-tab={tab}]"); await pg.wait_for_timeout(150)
            await pg.screenshot(path=f"{OUT}/v18_codex_{tab}_390.png")
        await pg.click("#btnCodexClose"); await pg.wait_for_timeout(200)
        # 업적
        await pg.evaluate("() => { const s=JSON.parse(localStorage.getItem('rc_save_v1')||'{}'); s.total=s.total||{}; s.total.delivered=140; s.total.stars=11; s.total.rush=4; s.total.express=2; s.total.masterClears=3; s.total.goldTotal=7400; s.total.clears=5; s.total.comboMax=12; s.total.trainsMax=5; s.total.capMax=9; s.total.wagons=3; s.total.endless=64; s.ach=s.ach||{}; s.ach.first=1; s.ach.hundred=1; s.ach.express=1; s.ach.codex=1; s.ach.rush1=1; localStorage.setItem('rc_save_v1', JSON.stringify(s)); }")
        await pg.reload(); await pg.wait_for_timeout(700)
        await pg.click("#btnAchTitle"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/v18_ach_390.png")
        await ctx.close()
        # 1280 / 320 / wide
        for (w,h,tag) in [(1280,800,"1280"),(320,568,"320"),(844,390,"wide")]:
            ctx, pg = await page(b,w,h)
            await pg.evaluate("() => RC.UI.startStage(4)"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => RC.bot({steps: 700})"); await pg.wait_for_timeout(1200)
            await pg.evaluate("() => { RC.G.S.money=3000; RC.G.buyTrain(); RC.G.buyTrain(); const t=RC.G.S.trains[0]; RC.G.tapTile(RC.G.idx(t.tx,t.ty)); RC.G.upgradeExpress(t.id); }")
            await pg.evaluate("() => { const S=RC.G.S; S.rush=null; S.rushT=0; RC.G.update(0.05); }")
            await pg.wait_for_timeout(900)
            await pg.screenshot(path=f"{OUT}/v18_game_{tag}.png")
            await pg.evaluate("() => RC.UI.showMap()"); await pg.wait_for_timeout(300)
            await pg.click("#diffToggle button[data-d=master]"); await pg.wait_for_timeout(250)
            await pg.screenshot(path=f"{OUT}/v18_map_master_{tag}.png")
            await pg.click("#btnMapBack"); await pg.wait_for_timeout(200)
            await pg.click("#btnCodexTitle"); await pg.wait_for_timeout(250)
            await pg.screenshot(path=f"{OUT}/v18_codex_cargo_{tag}.png")
            await ctx.close()
        await b.close()
asyncio.run(main())

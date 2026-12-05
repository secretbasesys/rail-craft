import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT=open("/workspace/work/rail-craft/bot.js").read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(800)
        await pg.evaluate("() => {"+BOT+"; return 1;}")
        await pg.evaluate("() => RC.UI.startEndless()"); await pg.wait_for_timeout(100)
        for chunk in range(6):
            r = await pg.evaluate("() => { const s=RC.bot({steps: 300}); return s; }")
            snap = await pg.evaluate("""() => { const S=RC.G.S;
              return {t:Math.round(S.time), out:S.stations.map(s=>s.out.length+'/'+s.cap+(S.tiles[s.tile].dirs?'':'x')),
                trains:S.trains.map(t=>t.state+':'+t.cargo.length), lost:S.lost, del:S.delivered, money:Math.round(S.money)}; }""")
            print(chunk, json.dumps(snap, ensure_ascii=False), flush=True)
        await b.close()
asyncio.run(main())

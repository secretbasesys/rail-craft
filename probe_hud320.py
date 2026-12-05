import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        for w in (320, 360, 390):
            ctx = await b.new_context(viewport={"width":w,"height":700}, device_scale_factor=2, is_mobile=True, has_touch=True)
            pg = await ctx.new_page()
            await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(800)
            await pg.evaluate("() => RC.UI.startStage(3)"); await pg.wait_for_timeout(600)
            m = await pg.evaluate("""() => {
              const row = document.querySelector('#hud .hud-row');
              const kids = Array.from(row.children).map(e => { const r=e.getBoundingClientRect(); return [e.className||e.id, Math.round(r.left), Math.round(r.right)]; });
              return {iw: window.innerWidth, rowW: Math.round(row.getBoundingClientRect().width), scroll: row.scrollWidth, kids};
            }""")
            print(w, json.dumps(m, ensure_ascii=False))
            await ctx.close()
        await b.close()
asyncio.run(main())

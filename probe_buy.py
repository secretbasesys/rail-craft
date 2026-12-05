import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        for (w,h) in [(844,390),(390,844),(320,568)]:
            ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2)
            pg = await ctx.new_page()
            await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(400)
            m = await pg.evaluate("""() => { const e=document.getElementById('btnTrain'); const r=e.getBoundingClientRect();
              const cs=getComputedStyle(e); return {cw:r.width, ch:r.height, sh:e.scrollHeight, pad:cs.padding, gap:cs.gap, kids:Array.from(e.children).map(k=>{const q=k.getBoundingClientRect(); return [k.tagName, Math.round(q.top), Math.round(q.bottom)];})}; }""")
            print(w,h,json.dumps(m,ensure_ascii=False))
            await ctx.close()
        await b.close()
asyncio.run(main())

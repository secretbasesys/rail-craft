import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        for (w,h,tag) in [(320,568,"320"),(740,360,"wide")]:
            ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2, is_mobile=True, has_touch=True)
            pg = await ctx.new_page()
            await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
            await pg.screenshot(path=f"/workspace/work/rail-craft/shots/v18_title_{tag}.png")
            m = await pg.evaluate("""() => { const ov=[...document.querySelectorAll('.title-btns .btn')].filter(b=>b.scrollWidth>b.clientWidth+1).map(b=>b.textContent+':'+b.scrollWidth+'/'+b.clientWidth);
               const tw=document.querySelector('.title-wrap').getBoundingClientRect(); return {ov, top:Math.round(tw.top), bottom:Math.round(tw.bottom), vh:innerHeight}; }""")
            print(tag, json.dumps(m, ensure_ascii=False))
            await ctx.close()
        await b.close()
asyncio.run(main())

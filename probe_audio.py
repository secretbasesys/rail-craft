import asyncio, os, json, math
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL="file:///workspace/work/rail-craft/index.html"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844})
        pg = await ctx.new_page()
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.click("#btnStart"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(400)
        await pg.evaluate("""() => {
          const A = RC.Audio.debug; const c = A.ctx();
          const an = c.createAnalyser(); an.fftSize = 4096;
          A.master().connect(an);
          window.__an = an; window.__buf = new Float32Array(an.fftSize);
          window.__peak = () => { an.getFloatTimeDomainData(window.__buf); let m=0, s=0; for (let i=0;i<window.__buf.length;i++){ const v=Math.abs(window.__buf[i]); if(v>m)m=v; s+=v*v;} return {peak:m, rms:Math.sqrt(s/window.__buf.length)}; };
        }""")
        await pg.evaluate("() => { RC.Audio.setMusic(true); RC.Audio.startMusic(); }")
        await pg.wait_for_timeout(1800)
        bgm = await pg.evaluate("() => window.__peak()")
        def db(x): return round(20*math.log10(max(x,1e-9)),1)
        print("BGM", db(bgm["peak"]), "dBFS peak", db(bgm["rms"]), "rms")
        names = ["click","tick","hammer","chuff","whistle","horn","coin","deliver","combo","error","overflow","sw","brake","buy","meet"]
        await pg.evaluate("() => RC.Audio.setMusic(false)")
        res={}
        for n in names:
            await pg.evaluate(f"() => RC.Audio.play('{n}')")
            await pg.wait_for_timeout(120)
            pk = await pg.evaluate("() => window.__peak()")
            res[n]=db(pk["peak"])
        print(json.dumps(res, ensure_ascii=False))
        await b.close()
asyncio.run(main())

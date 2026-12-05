import asyncio, os, json, math
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
URL="file:///workspace/work/rail-craft/index.html"
def db(x): return round(20*math.log10(max(x,1e-9)),1)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.click("#btnStart"); await pg.wait_for_timeout(300)
        await pg.evaluate("() => RC.UI.startStage(0)"); await pg.wait_for_timeout(500)
        await pg.evaluate("""() => {
          const A = RC.Audio.debug, c = A.ctx();
          const an = c.createAnalyser(); an.fftSize = 4096; A.master().connect(an);
          window.__an = an; window.__buf = new Float32Array(an.fftSize);
          window.__max = 0; window.__rms = 0;
          window.__hold = () => { window.__max = 0; window.__rms = 0; const t0 = performance.now();
            const step = () => { an.getFloatTimeDomainData(window.__buf); let m=0, s=0;
              for (let i=0;i<window.__buf.length;i++){ const v=Math.abs(window.__buf[i]); if(v>m)m=v; s+=v*v; }
              window.__max = Math.max(window.__max, m); window.__rms = Math.max(window.__rms, Math.sqrt(s/window.__buf.length));
              if (performance.now()-t0 < 500) requestAnimationFrame(step); };
            requestAnimationFrame(step); };
        }""")
        await pg.evaluate("() => { RC.Audio.setMusic(true); RC.Audio.startMusic(); window.__hold(); }")
        await pg.wait_for_timeout(700)
        bgm = await pg.evaluate("() => ({max:window.__max, rms:window.__rms})")
        print("BGM", db(bgm["max"]), db(bgm["rms"]))
        await pg.evaluate("() => RC.Audio.setMusic(false)")
        await pg.wait_for_timeout(200)
        res={}
        for n in ["click","tick","hammer","chuff","whistle","horn","coin","deliver","combo","error","overflow","sw","brake","buy","meet"]:
            await pg.evaluate(f"() => {{ RC.Audio.play('{n}'); window.__hold(); }}")
            await pg.wait_for_timeout(600)
            pk = await pg.evaluate("() => window.__max")
            res[n]=db(pk)
        print(json.dumps(res, ensure_ascii=False))
        await b.close()
asyncio.run(main())

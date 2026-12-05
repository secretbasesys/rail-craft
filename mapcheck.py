import asyncio, os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/workspace/.cache/chrome/chrome-linux64/chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":390,"height":844})
        await pg.goto("file:///workspace/work/rail-craft/index.html"); await pg.wait_for_timeout(900)
        out = await pg.evaluate("""() => RC.STAGES.map(d => {
          const m = RC.parseMap(d);
          return {id:d.id, name:d.name, n:m.stations.length,
            st:m.stations.map(s=>({x:s.x,y:s.y,t:s.type,name:s.name,def:/\\d$/.test(s.name)}))};
        })""")
        for o in out:
            bad=[s for s in o["st"] if s["def"]]
            print(o["id"], o["name"], o["n"], "custom" if not bad else "DEFAULT:"+json.dumps(bad, ensure_ascii=False))
        await b.close()
asyncio.run(main())

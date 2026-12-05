"""레일 크래프트 v1.9 — 무한 배차 밸런스(시드 고정) 측정
시드마다 페이지를 새로 열어 판을 고정하고 봇을 300초 돌립니다.
"""
import asyncio, os, sys, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.cache/sysroot/lib/x86_64-linux-gnu")
from playwright.async_api import async_playwright
BOT = open("/workspace/work/rail-craft/bot.js").read()
URL = "file:///workspace/work/rail-craft/index.html"
CH = "/workspace/.cache/chrome/chrome-linux64/chrome"
SEEDS = [int(x) for x in (sys.argv[1].split(",") if len(sys.argv) > 1 else ["7", "101", "202", "303", "404", "505", "606", "707", "808", "909"])]

async def main():
    rows = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CH, args=["--no-sandbox"])
        for seed in SEEDS:
            ctx = await b.new_context(viewport={"width": 390, "height": 844})
            pg = await ctx.new_page()
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto(URL); await pg.wait_for_timeout(700)
            await pg.evaluate("() => {" + BOT + "; return 1;}")
            r = await pg.evaluate("""(seed) => {
              RC.UI.startEndless();
              const S = RC.G.start(RC.ENDLESS, { mode: 'endless', stageIndex: 0, seed });
              const marks = [];
              let steps = 0;
              while (steps < 6200 && S.status === 'play') {
                RC.bot({ steps: 200, maxBuild: steps === 0 ? 2 : 0 });
                steps += 200;
                marks.push([Math.round(S.time), S.lost, S.delivered, S.stations.length, S.trains.length, Math.round(S.money), S.stations.reduce((a, s) => a + s.out.length, 0)]);
              }
              return Object.assign({}, RC.G.summary(), { seed, marks });
            }""", seed)
            r["err"] = errs[:2]
            rows.append(r)
            print(json.dumps({k: r[k] for k in ("seed", "status", "time", "lost", "delivered", "stations", "trains", "money", "rushDone", "err")}, ensure_ascii=False), flush=True)
            await ctx.close()
        await b.close()
    for r in rows:
        print("seed", r["seed"], "every60", [m for m in r["marks"] if m[0] % 60 < 20], flush=True)
    won = sum(1 for r in rows if r["status"] == "won")
    print("wins", won, "/", len(rows), "avg", round(sum(r["time"] for r in rows) / len(rows), 1),
          "min", min(r["time"] for r in rows), "max", max(r["time"] for r in rows))
    json.dump(rows, open("/workspace/work/rail-craft/endless_v19.json", "w"), ensure_ascii=False, indent=1)
asyncio.run(main())

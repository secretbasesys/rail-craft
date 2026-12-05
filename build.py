#!/usr/bin/env python3
import base64, os, sys, json

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/downloads/rail-craft.html"

def b64(path):
    with open(os.path.join(ROOT, path), "rb") as f:
        return base64.b64encode(f.read()).decode()

def data_uri(path):
    ext = path.rsplit(".", 1)[-1]
    mime = {"webp": "image/webp", "woff2": "font/woff2", "png": "image/png"}[ext]
    return "data:" + mime + ";base64," + b64(path)

html = open(os.path.join(ROOT, "src/page.html"), encoding="utf-8").read()
css = open(os.path.join(ROOT, "src/style.css"), encoding="utf-8").read()
for f in ("Galmuri11.woff2", "Galmuri11-Bold.woff2"):
    css = css.replace('url("%s")' % f, 'url("%s")' % data_uri("src/" + f))

assets = {}
for f in sorted(os.listdir(os.path.join(ROOT, "assets"))):
    if f.endswith((".png", ".webp")):
        assets[f.rsplit(".", 1)[0]] = data_uri("assets/" + f)

html = html.replace('<link rel="stylesheet" href="src/style.css">', "<style>\n" + css + "\n</style>")

js = []
for s in ["src/data.js", "src/audio.js", "src/render.js", "src/game.js", "src/ui.js"]:
    js.append("/* ==== " + s + " ==== */\n" + open(os.path.join(ROOT, s), encoding="utf-8").read())
    html = html.replace('<script src="%s"></script>' % s, "")
bundle = "\n<script>\nwindow.RC_ASSETS = " + json.dumps(assets, ensure_ascii=False) + ";\n</script>\n<script>\n" + "\n".join(js) + "\n</script>"
html = html.replace("</body>", bundle + "\n</body>")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(html)
print("built", OUT, round(os.path.getsize(OUT) / 1024 / 1024, 2), "MB | assets", len(assets))

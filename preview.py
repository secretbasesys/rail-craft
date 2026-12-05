import os, sys
from PIL import Image
OUT = "assets"
def sheet(paths, cols, scale, out, bg=(238,234,222,255), pad=6):
    ims = [Image.open(os.path.join(OUT, p)) for p in paths]
    ims = [im.resize((im.width*scale, im.height*scale), Image.NEAREST) for im in ims]
    cw = max(i.width for i in ims) + pad; ch = max(i.height for i in ims) + pad
    rows = (len(ims)+cols-1)//cols
    s = Image.new("RGBA", (cols*cw+pad, rows*ch+pad), bg)
    for i, im in enumerate(ims):
        x = pad + (i % cols) * cw; y = pad + (i // cols) * ch
        s.paste(im, (x, y), im)
    s.save(out); print(out, s.size)

which = sys.argv[1] if len(sys.argv) > 1 else "all"
if which in ("tiles", "all"):
    for b in ["plain", "river", "coal", "iron", "port", "canyon", "snow", "metro"]:
        sheet([f"t_{b}_{k}.png" for k in ["grass1","grass2","grass3","forest","forest2","rock","rock2","water1","water2","bush"]], 5, 4, f"preview_tiles_{b}.png")
if which in ("st", "all"):
    sheet([f"st_{k}.png" for k in ["farm","mine","iron","port","town","city"]], 3, 3, "preview_stations.png")
if which in ("tr", "all"):
    sheet([f"loco_{k}.png" for k in ["e","s","w","n"]] + [f"loco_x_{k}.png" for k in ["e","s","w","n"]] + [f"wagon_{k}_e.png" for k in ["empty","wheat","coal","steel","fish","people","log"]], 6, 4, "preview_trains.png")
if which in ("ico", "all"):
    sheet([f"cargo_{k}.png" for k in ["wheat","coal","steel","fish","people"]] + [f"ui_{k}.png" for k in ["coin","star","clock","pause","play","ff","hammer","trash","train","wagon","sound","soundoff","close","gear","ledger","arrow","switch"]], 6, 4, "preview_icons.png")

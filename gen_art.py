#!/usr/bin/env python3
"""레일 크래프트 — 코드 픽셀 아트 생성기.
32px 타일 8개 바이옴, 역 건물 6종, 기관차/화차 4방향, 화물 아이콘 5종, UI 아이콘.
도형/이모지 대신 도트 단위로 직접 그립니다.
"""
import os, math, random
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "assets")
RAW = os.path.join(ROOT, "assets_raw")
T = 32

OUTLINE = (58, 40, 28, 255)

BIOMES = {
    "plain": dict(g1=(126, 200, 80), g2=(110, 182, 66), g3=(78, 143, 46), g4=(150, 216, 104),
                  water=(74, 168, 216), water2=(120, 208, 238), water3=(46, 127, 174),
                  rock=(146, 138, 126), rock2=(110, 102, 94), rock3=(178, 170, 156),
                  tree=(58, 138, 62), tree2=(44, 112, 52), tree3=(92, 174, 82),
                  flower=[(255, 232, 96), (255, 255, 255), (255, 160, 190)],
                  snow=False, dry=False),
    "river": dict(g1=(122, 196, 86), g2=(106, 178, 64), g3=(74, 140, 44), g4=(148, 214, 108),
                  water=(66, 160, 214), water2=(118, 206, 238), water3=(40, 120, 170),
                  rock=(140, 134, 120), rock2=(104, 100, 90), rock3=(172, 166, 150),
                  tree=(56, 140, 66), tree2=(42, 110, 50), tree3=(90, 178, 86),
                  flower=[(255, 236, 110), (255, 255, 255)], snow=False, dry=False),
    "coal": dict(g1=(112, 152, 74), g2=(96, 134, 60), g3=(66, 98, 42), g4=(136, 174, 92),
                 water=(62, 122, 138), water2=(104, 166, 182), water3=(38, 88, 104),
                 rock=(104, 104, 112), rock2=(76, 78, 88), rock3=(138, 138, 148),
                 tree=(50, 110, 56), tree2=(38, 86, 46), tree3=(80, 146, 70),
                 flower=[(210, 214, 220)], snow=False, dry=False),
    "iron": dict(g1=(170, 158, 92), g2=(152, 140, 76), g3=(116, 104, 54), g4=(192, 180, 112),
                 water=(86, 132, 150), water2=(126, 176, 190), water3=(58, 96, 116),
                 rock=(164, 106, 80), rock2=(126, 76, 58), rock3=(198, 142, 112),
                 tree=(96, 128, 62), tree2=(76, 100, 48), tree3=(128, 162, 84),
                 flower=[(240, 170, 90)], snow=False, dry=True),
    "port": dict(g1=(108, 178, 118), g2=(92, 158, 100), g3=(64, 118, 72), g4=(136, 204, 142),
                 water=(62, 150, 200), water2=(114, 196, 230), water3=(40, 108, 158),
                 rock=(120, 134, 142), rock2=(88, 100, 110), rock3=(156, 172, 180),
                 tree=(52, 132, 78), tree2=(38, 102, 60), tree3=(88, 168, 106),
                 flower=[(250, 246, 230), (180, 220, 255)], snow=False, dry=False),
    "canyon": dict(g1=(198, 168, 92), g2=(180, 148, 76), g3=(138, 108, 52), g4=(220, 192, 116),
                   water=(70, 152, 172), water2=(114, 192, 210), water3=(44, 112, 132),
                   rock=(184, 118, 72), rock2=(144, 86, 50), rock3=(214, 154, 100),
                   tree=(112, 132, 56), tree2=(88, 104, 44), tree3=(146, 168, 78),
                   flower=[(246, 214, 120)], snow=False, dry=True),
    "snow": dict(g1=(232, 240, 250), g2=(212, 226, 242), g3=(172, 192, 214), g4=(250, 252, 255),
                 water=(120, 188, 226), water2=(176, 224, 246), water3=(88, 148, 192),
                 rock=(142, 158, 174), rock2=(106, 122, 140), rock3=(186, 200, 214),
                 tree=(46, 102, 84), tree2=(34, 80, 66), tree3=(70, 130, 106),
                 flower=[(255, 255, 255)], snow=True, dry=False),
    "metro": dict(g1=(124, 186, 100), g2=(108, 168, 84), g3=(78, 130, 60), g4=(152, 208, 124),
                  water=(70, 164, 214), water2=(122, 208, 238), water3=(44, 122, 172),
                  rock=(132, 134, 146), rock2=(100, 102, 114), rock3=(168, 170, 182),
                  tree=(60, 148, 74), tree2=(46, 116, 56), tree3=(96, 184, 96),
                  flower=[(255, 224, 96), (255, 255, 255), (255, 168, 200)], snow=False, dry=False),
}

def new(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))

def C(img):
    return ImageDraw.Draw(img)

def put(d, x, y, col):
    d.point((x, y), fill=col)

def rect(d, x0, y0, x1, y1, col):
    d.rectangle([x0, y0, x1, y1], fill=col)

def shaded_rect(img, x0, y0, x1, y1, base, light, dark, ol=OUTLINE):
    d = C(img)
    d.rectangle([x0, y0, x1, y1], fill=base, outline=ol)
    d.line([x0 + 1, y0 + 1, x1 - 1, y0 + 1], fill=light)
    d.line([x0 + 1, y0 + 1, x0 + 1, y1 - 1], fill=light)
    d.line([x0 + 1, y1 - 1, x1 - 1, y1 - 1], fill=dark)
    d.line([x1 - 1, y0 + 1, x1 - 1, y1 - 1], fill=dark)

def grass_tile(p, variant=0, rng=None):
    img = new(T, T); d = C(img)
    rng = rng or random.Random(variant * 77 + 3)
    d.rectangle([0, 0, T - 1, T - 1], fill=p["g1"])
    # 2톤 체커 디더
    for y in range(0, T, 2):
        for x in range(0, T, 2):
            if (x // 2 + y // 2) % 2 == 0:
                d.point((x, y), fill=p["g2"])
    # 풀잎 결
    for _ in range(7 + variant * 2):
        x = rng.randrange(1, T - 2); y = rng.randrange(2, T - 2)
        d.line([x, y, x, y - 2], fill=p["g3"])
        d.point((x + 1, y - 1), fill=p["g4"])
    # 꽃
    if variant >= 1 and rng.random() < 0.85:
        col = p["flower"][rng.randrange(len(p["flower"]))]
        for _ in range(2 if variant == 1 else 3):
            x = rng.randrange(3, T - 4); y = rng.randrange(4, T - 4)
            d.point((x, y), fill=col)
            d.point((x + 1, y), fill=col)
            d.point((x, y + 1), fill=col)
            d.point((x, y - 1), fill=(255, 255, 255, 235) if col != (255, 255, 255, 255) else (250, 214, 90, 255))
            d.point((x, y + 2), fill=p["g3"])
    # 가장자리 살짝 어둡게
    d.line([0, T - 1, T - 1, T - 1], fill=(0, 0, 0, 26))
    d.line([T - 1, 0, T - 1, T - 1], fill=(0, 0, 0, 18))
    if p["snow"]:
        for _ in range(12):
            x = rng.randrange(0, T); y = rng.randrange(0, T)
            d.point((x, y), fill=(255, 255, 255, 200))
    if p["dry"]:
        for _ in range(6):
            x = rng.randrange(1, T - 2); y = rng.randrange(1, T - 2)
            d.point((x, y), fill=(0, 0, 0, 22))
    return img

def tree_round(p, rng, big=True):
    """둥근 나무 한 그루 — 줄기 + 3톤 잎 + 하이라이트."""
    img = new(T, T); d = C(img)
    d.rectangle([0, 0, T - 1, T - 1], fill=p["g1"])
    # 그림자
    d.ellipse([10, 23, 27, 30], fill=(0, 0, 0, 40))
    # 줄기
    d.rectangle([15, 21, 18, 28], fill=(120, 82, 48, 255), outline=(70, 46, 26, 255))
    # 잎 덩어리 3개
    blobs = [(16, 14, 11), (11, 18, 8), (21, 18, 8)] if big else [(16, 17, 9), (12, 20, 6)]
    for (cx, cy, r) in blobs:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=p["tree2"], outline=OUTLINE)
    for (cx, cy, r) in blobs:
        d.ellipse([cx - r + 1, cy - r + 1, cx + r - 2, cy + r - 3], fill=p["tree"])
    # 하이라이트
    d.ellipse([12, 8, 19, 13], fill=p["tree3"])
    d.point((11, 10), fill=p["tree3"]); d.point((20, 17), fill=p["tree3"])
    # 클러스터 잎 결
    for _ in range(10):
        x = rng.randrange(8, 25); y = rng.randrange(7, 21)
        if img.getpixel((x, y))[3] > 0 and img.getpixel((x, y))[1] > 100:
            d.point((x, y), fill=p["tree2"] if rng.random() < 0.5 else p["tree3"])
    if p["snow"]:
        d.ellipse([11, 6, 21, 10], fill=(245, 250, 255, 255))
        d.ellipse([9, 13, 14, 16], fill=(235, 244, 252, 255))
    return img

def pine(p, rng):
    img = new(T, T); d = C(img)
    d.rectangle([0, 0, T - 1, T - 1], fill=p["g1"])
    d.ellipse([10, 24, 25, 30], fill=(0, 0, 0, 36))
    d.rectangle([15, 22, 17, 28], fill=(112, 76, 46, 255), outline=(64, 42, 24, 255))
    for i, (cy, hw) in enumerate([(21, 10), (16, 8), (11, 6)]):
        d.polygon([(16, cy - 9), (16 - hw, cy + 3), (16 + hw, cy + 3)], fill=p["tree2"], outline=OUTLINE)
        d.polygon([(16, cy - 8), (16 - hw + 2, cy + 2), (16 + hw - 1, cy + 2)], fill=p["tree"])
        d.line([16, cy - 8, 16 - hw + 2, cy + 1], fill=p["tree3"])
    if p["snow"]:
        d.polygon([(16, 2), (11, 9), (21, 9)], fill=(248, 252, 255, 255))
        d.line([12, 12, 20, 12], fill=(250, 253, 255, 235))
    return img

def rock_tile(p, rng, big=True):
    img = new(T, T); d = C(img)
    d.rectangle([0, 0, T - 1, T - 1], fill=p["g1"])
    for _ in range(4):
        x = rng.randrange(2, 28); y = rng.randrange(3, 28)
        d.point((x, y), fill=p["g2"])
    if big:
        d.polygon([(3, 29), (6, 15), (13, 8), (22, 9), (28, 16), (29, 29)], fill=p["rock2"], outline=OUTLINE)
        d.polygon([(6, 28), (8, 17), (14, 11), (21, 12), (26, 18), (27, 28)], fill=p["rock"])
        d.polygon([(8, 17), (14, 11), (18, 13), (12, 19)], fill=p["rock3"])
        d.polygon([(18, 13), (21, 12), (26, 18), (24, 21), (19, 18)], fill=p["rock2"])
        d.line([(14, 20), (17, 26)], fill=p["rock2"]); d.line([(21, 21), (22, 26)], fill=p["rock2"])
        if p["snow"]:
            d.polygon([(8, 17), (14, 11), (21, 12), (18, 15), (11, 16)], fill=(246, 250, 255, 255))
    else:
        d.polygon([(8, 28), (10, 19), (16, 15), (23, 19), (24, 28)], fill=p["rock2"], outline=OUTLINE)
        d.polygon([(10, 27), (12, 21), (16, 17), (22, 21), (23, 27)], fill=p["rock"])
        d.line([(12, 21), (16, 18), (19, 20)], fill=p["rock3"])
    # 이끼/풀
    rng2 = random.Random(rng.randint(0, 999))
    for _ in range(3):
        x = rng2.randrange(4, 27); y = rng2.randrange(24, 30)
        d.point((x, y), fill=p["g3"])
    return img

def water_frame(p, frame=0):
    img = new(T, T); d = C(img)
    d.rectangle([0, 0, T - 1, T - 1], fill=p["water"])
    # 옅은 물결 (체커 디더)
    for y in range(0, T, 4):
        for x in range(0, T, 4):
            if (x // 4 + y // 4) % 2 == 0:
                d.point((x, y), fill=p["water3"]); d.point((x + 1, y), fill=p["water3"])
    # 잔물결 2프레임
    off = 0 if frame == 0 else 6
    for (y, x0, ln) in [(6, 4, 8), (13, 16, 9), (21, 2, 7), (27, 18, 8)]:
        sx = (x0 + off) % 26 + 3
        for i in range(ln):
            if sx + i < T - 1:
                d.point((sx + i, y), fill=p["water2"])
        d.point((sx, y + 1), fill=p["water2"])
    for _ in range(3):
        d.point((random.Random(frame * 31 + _).randrange(2, 30), random.Random(frame * 17 + _).randrange(2, 30)), fill=(255, 255, 255, 190))
    d.line([0, 0, T - 1, 0], fill=(0, 0, 0, 16))
    return img

def shore_mask(p):
    """물 가장자리 거품 — 물 타일 위에 겹쳐 그립니다."""
    img = new(T, T); d = C(img)
    return img

# ── 역 건물 ──────────────────────────────────────────────
SW, SH = 58, 50

def station_base(img, w=44):
    d = C(img)
    x0 = (SW - w) // 2
    d.rectangle([x0, SH - 9, x0 + w, SH - 3], fill=(206, 190, 158, 255), outline=(120, 100, 74, 255))
    for x in range(x0 + 4, x0 + w, 7):
        d.line([x, SH - 8, x, SH - 4], fill=(166, 148, 118, 255))
    d.line([x0 + 1, SH - 9, x0 + w - 1, SH - 9], fill=(240, 228, 200, 255))

def roof(img, x0, y0, x1, y1, col, col_light, col_dark):
    d = C(img)
    d.polygon([(x0 - 3, y1), (x0 + 3, y0), (x1 - 3, y0), (x1 + 3, y1)], fill=col, outline=OUTLINE)
    d.polygon([(x0 - 1, y1 - 1), (x0 + 4, y0 + 1), (x1 - 4, y0 + 1), (x1 + 1, y1 - 1)], fill=col_light)
    for x in range(x0 + 2, x1 - 1, 5):
        d.line([x, y0 + 2, x - 2, y1 - 2], fill=col_dark)

def b_farm():
    img = new(SW, SH); d = C(img)
    station_base(img, 50)
    # 사일로
    shaded_rect(img, 40, 14, 50, 40, (198, 194, 182), (224, 220, 208), (156, 152, 142))
    d.ellipse([39, 8, 51, 18], fill=(188, 184, 170), outline=OUTLINE)
    d.ellipse([41, 10, 48, 15], fill=(210, 206, 192))
    # 헛간 몸체
    shaded_rect(img, 7, 24, 37, 42, (198, 74, 58), (222, 108, 88), (152, 48, 40))
    # 지붕
    roof(img, 5, 13, 39, 25, (150, 62, 50), (182, 88, 72), (118, 44, 36))
    # 흰 트림 + 문
    d.rectangle([15, 31, 27, 42], fill=(238, 228, 208), outline=(120, 96, 70))
    d.line([21, 32, 21, 42], fill=(150, 120, 84)); d.line([16, 36, 26, 36], fill=(150, 120, 84))
    d.line([8, 24, 36, 24], fill=(238, 228, 208))
    # 다락 창
    d.rectangle([19, 17, 25, 22], fill=(120, 80, 54), outline=(90, 58, 38))
    d.point((21, 19), fill=(255, 236, 150)); d.point((23, 20), fill=(255, 236, 150))
    # 밀단
    for (x, y) in [(43, 44), (49, 44)]:
        d.polygon([(x - 3, y), (x, y - 6), (x + 3, y)], fill=(224, 184, 76), outline=(150, 116, 40))
        d.line([x, y - 6, x, y - 1], fill=(180, 140, 52))
    return img

def b_mine():
    img = new(SW, SH); d = C(img)
    station_base(img, 46)
    # 언덕
    d.ellipse([4, 18, 54, 44], fill=(96, 90, 84), outline=OUTLINE)
    d.ellipse([6, 20, 52, 42], fill=(120, 114, 104))
    # 갱 입구
    d.polygon([(22, 40), (22, 30), (28, 24), (34, 30), (34, 40)], fill=(48, 42, 40), outline=(30, 26, 24))
    d.polygon([(24, 39), (24, 31), (28, 27), (32, 31), (32, 39)], fill=(24, 20, 20))
    # 지지대
    d.line([20, 40, 20, 27], fill=(122, 84, 48)); d.line([36, 40, 36, 27], fill=(122, 84, 48))
    d.line([19, 28, 37, 28], fill=(146, 102, 58))
    # 머리 틀 + 바퀴
    d.line([14, 26, 14, 12], fill=(146, 102, 58)); d.line([44, 26, 44, 12], fill=(146, 102, 58))
    d.line([13, 13, 45, 13], fill=(122, 84, 48))
    d.line([14, 24, 44, 24], fill=(168, 120, 66))
    d.ellipse([26, 6, 34, 14], fill=(180, 176, 166), outline=OUTLINE)
    d.line([30, 7, 30, 13], fill=(120, 116, 108)); d.line([27, 10, 33, 10], fill=(120, 116, 108))
    # 석탄 더미
    for (x, y, r) in [(14, 42, 4), (20, 44, 3), (45, 43, 4)]:
        d.ellipse([x - r, y - r, x + r, y + r], fill=(54, 52, 58), outline=(38, 36, 40))
        d.point((x - 1, y - 1), fill=(96, 96, 104))
    # 램프
    d.rectangle([42, 30, 45, 35], fill=(255, 214, 96), outline=(120, 88, 40))
    d.point((43, 32), fill=(255, 250, 210))
    return img

def b_iron():
    img = new(SW, SH); d = C(img)
    station_base(img, 48)
    # 벽돌 몸체
    shaded_rect(img, 8, 20, 44, 42, (166, 92, 66), (196, 120, 88), (124, 64, 46))
    for y in range(24, 41, 4):
        d.line([9, y, 43, y], fill=(140, 74, 54))
        for x in range(12 + (y // 4 % 2) * 4, 43, 8):
            d.line([x, y - 4, x, y], fill=(140, 74, 54))
    # 톱니 지붕
    for i in range(4):
        x = 7 + i * 10
        d.polygon([(x, 20), (x + 5, 12), (x + 10, 20)], fill=(96, 88, 92), outline=(58, 52, 56))
        d.line([x + 1, 19, x + 5, 14], fill=(140, 134, 138))
    # 굴뚝 2
    for x in [16, 36]:
        shaded_rect(img, x, 3, x + 6, 16, (140, 78, 58), (176, 106, 80), (104, 54, 40))
        d.rectangle([x - 1, 2, x + 7, 4], fill=(96, 90, 92))
    # 용광로 불빛
    d.rectangle([23, 30, 31, 40], fill=(255, 150, 50), outline=(120, 52, 30))
    d.rectangle([25, 32, 29, 38], fill=(255, 226, 120))
    d.line([20, 42, 40, 42], fill=(80, 60, 50))
    return img

def b_port():
    img = new(SW, SH); d = C(img)
    # 부두 판자
    d.rectangle([2, 36, 55, 45], fill=(172, 130, 84), outline=(108, 78, 48))
    for x in range(4, 55, 6):
        d.line([x, 37, x, 44], fill=(146, 108, 68))
    d.line([2, 39, 55, 39], fill=(196, 156, 106))
    # 창고
    shaded_rect(img, 8, 20, 38, 38, (222, 210, 182), (240, 232, 210), (184, 170, 142))
    roof(img, 6, 12, 40, 21, (74, 116, 158), (104, 150, 190), (54, 88, 124))
    d.rectangle([20, 28, 28, 38], fill=(120, 92, 60), outline=(84, 62, 40))
    d.line([24, 28, 24, 38], fill=(92, 70, 46))
    # 크레인
    d.line([46, 40, 46, 12], fill=(102, 106, 112)); d.line([47, 40, 47, 12], fill=(150, 154, 160))
    d.line([40, 14, 54, 14], fill=(130, 134, 140)); d.line([40, 15, 54, 15], fill=(160, 164, 170))
    d.line([52, 15, 52, 26], fill=(90, 90, 96)); d.polygon([(50, 26), (54, 26), (52, 30)], fill=(70, 70, 76))
    # 통
    for (x, y) in [(41, 40), (45, 40)]:
        d.rectangle([x, y - 6, x + 5, y], fill=(150, 106, 58), outline=(96, 64, 34))
        d.line([x, y - 4, x + 5, y - 4], fill=(196, 150, 96))
    return img

def b_town():
    img = new(SW, SH); d = C(img)
    station_base(img, 52)
    # 집 1
    shaded_rect(img, 6, 26, 28, 42, (240, 228, 200), (252, 246, 224), (204, 188, 156))
    roof(img, 4, 16, 30, 27, (198, 96, 62), (226, 130, 92), (154, 68, 42))
    d.rectangle([13, 31, 20, 42], fill=(120, 84, 54), outline=(84, 58, 36))
    d.rectangle([8, 29, 12, 33], fill=(160, 214, 236), outline=(84, 120, 140))
    d.point((9, 30), fill=(230, 246, 255))
    # 집 2
    shaded_rect(img, 31, 30, 52, 42, (226, 214, 186), (242, 234, 212), (190, 176, 146))
    roof(img, 29, 20, 54, 31, (176, 84, 58), (206, 118, 84), (136, 58, 40))
    d.rectangle([39, 34, 45, 42], fill=(120, 84, 54), outline=(84, 58, 36))
    d.rectangle([48, 33, 51, 36], fill=(160, 214, 236), outline=(84, 120, 140))
    # 굴뚝
    d.rectangle([34, 15, 37, 21], fill=(150, 96, 70), outline=(96, 60, 42))
    # 울타리
    for x in range(4, 55, 6):
        d.line([x, 44, x, 47], fill=(232, 224, 202))
    d.line([3, 45, 55, 45], fill=(232, 224, 202))
    # 가로등
    d.line([28, 44, 28, 34], fill=(86, 80, 74)); d.rectangle([26, 32, 30, 35], fill=(255, 224, 128), outline=(120, 90, 40))
    return img

def b_city():
    img = new(SW, SH); d = C(img)
    station_base(img, 52)
    # 뒤 건물
    shaded_rect(img, 6, 14, 24, 42, (214, 208, 196), (236, 232, 222), (176, 170, 158))
    for y in range(18, 40, 6):
        for x in range(9, 22, 5):
            d.rectangle([x, y, x + 2, y + 3], fill=(132, 176, 196), outline=(96, 130, 148))
    # 앞 건물
    shaded_rect(img, 26, 20, 52, 42, (232, 224, 206), (250, 244, 228), (196, 184, 162))
    d.rectangle([26, 16, 52, 21], fill=(150, 96, 70), outline=(96, 60, 42))
    for y in range(25, 40, 6):
        for x in range(30, 50, 6):
            d.rectangle([x, y, x + 3, y + 3], fill=(160, 206, 226), outline=(96, 132, 150))
            d.point((x + 1, y + 1), fill=(236, 250, 255))
    d.rectangle([36, 34, 42, 42], fill=(110, 82, 56), outline=(74, 52, 34))
    # 시계탑
    shaded_rect(img, 42, 4, 50, 17, (222, 214, 196), (244, 238, 222), (182, 174, 156))
    d.polygon([(41, 5), (46, 0), (51, 5)], fill=(150, 96, 70), outline=(96, 60, 42))
    d.ellipse([44, 7, 48, 11], fill=(255, 246, 214), outline=(120, 96, 60))
    d.line([46, 8, 46, 9], fill=(80, 60, 40)); d.line([46, 9, 47, 9], fill=(80, 60, 40))
    return img

STATIONS = {"farm": b_farm, "mine": b_mine, "iron": b_iron, "port": b_port, "town": b_town, "city": b_city}

# ── 기차 ────────────────────────────────────────────────
def loco(facing="e", express=False):
    W, H = 34, 20
    img = new(W, H); d = C(img)
    body = (200, 64, 52) if not express else (58, 106, 176)
    body_l = (232, 104, 86) if not express else (94, 146, 214)
    body_d = (150, 40, 34) if not express else (36, 72, 128)
    # 차체 (오른쪽이 앞)
    d.rectangle([2, 5, 30, 15], fill=body, outline=OUTLINE)
    d.line([3, 6, 29, 6], fill=body_l)
    d.line([3, 14, 29, 14], fill=body_d)
    # 보일러 (앞쪽 둥근 부분)
    d.rectangle([20, 4, 29, 16], fill=body, outline=OUTLINE)
    d.ellipse([22, 5, 31, 15], fill=(56, 52, 54), outline=OUTLINE)
    d.ellipse([24, 7, 29, 13], fill=(82, 80, 82))
    d.point((26, 9), fill=(220, 220, 220))
    # 굴뚝
    d.rectangle([23, 1, 27, 6], fill=(64, 60, 62), outline=OUTLINE)
    d.rectangle([22, 0, 28, 2], fill=(90, 86, 88))
    # 캐빈
    d.rectangle([4, 3, 12, 17], fill=body_d, outline=OUTLINE)
    d.rectangle([6, 5, 10, 8], fill=(176, 226, 240), outline=(80, 100, 108))
    d.point((7, 6), fill=(240, 252, 255))
    # 노란 장식
    d.line([3, 10, 29, 10], fill=(240, 196, 84))
    d.line([3, 11, 29, 11], fill=(190, 148, 52))
    # 바퀴 (아래로 살짝)
    for x in [7, 15, 24]:
        d.ellipse([x - 3, 14, x + 3, 19], fill=(48, 44, 46), outline=(28, 26, 28))
        d.ellipse([x - 1, 16, x + 1, 18], fill=(140, 136, 132))
    # 배수관/연결
    d.rectangle([0, 8, 3, 12], fill=(70, 66, 68), outline=(40, 38, 40))
    # 방향 표시 — 앞쪽 밝은 램프
    d.point((32, 10), fill=(255, 240, 170))
    d.point((31, 10), fill=(255, 240, 170))
    return img

def wagon(kind="empty", express=False):
    W, H = 26, 18
    img = new(W, H); d = C(img)
    base = (128, 96, 62) if not express else (92, 108, 140)
    base_l = (160, 124, 84) if not express else (122, 140, 172)
    base_d = (94, 68, 42) if not express else (64, 78, 106)
    d.rectangle([1, 4, 24, 14], fill=base, outline=OUTLINE)
    d.line([2, 5, 23, 5], fill=base_l)
    d.line([2, 13, 23, 13], fill=base_d)
    # 판자 결
    for x in range(4, 23, 3):
        d.line([x, 6, x, 12], fill=base_d)
    # 화물
    CARG = {"wheat": (226, 186, 76), "coal": (54, 52, 58), "steel": (150, 160, 174),
            "fish": (84, 190, 196), "people": (238, 142, 150)}
    if kind in CARG:
        col = CARG[kind]
        d.rectangle([4, 6, 14, 11], fill=col, outline=(60, 44, 34))
        d.line([5, 7, 12, 7], fill=tuple(min(255, c + 40) for c in col[:3]))
    elif kind == "log":
        for i in range(3):
            d.ellipse([5 + i * 5, 6, 11 + i * 5, 12], fill=(156, 108, 64), outline=(96, 64, 38))
            d.point((8 + i * 5, 9), fill=(110, 76, 46))
    for x in [6, 18]:
        d.ellipse([x - 3, 13, x + 3, 18], fill=(48, 44, 46), outline=(28, 26, 28))
        d.ellipse([x - 1, 15, x + 1, 17], fill=(140, 136, 132))
    d.rectangle([0, 7, 2, 12], fill=(70, 66, 68), outline=(40, 38, 40))
    return img

def rot4(img):
    return {"e": img, "s": img.rotate(-90, expand=True), "w": img.rotate(180, expand=True),
            "n": img.rotate(90, expand=True)}

# ── 화물 아이콘 ──────────────────────────────────────────
def cargo_icon(kind):
    S = 16
    img = new(S, S); d = C(img)
    if kind == "wheat":
        d.line([8, 14, 8, 5], fill=(150, 108, 40))
        for y in range(5, 13, 2):
            d.line([8, y, 5, y - 2], fill=(238, 194, 72))
            d.line([8, y, 11, y - 2], fill=(238, 194, 72))
            d.point((5, y - 2), fill=(255, 224, 120)); d.point((11, y - 2), fill=(255, 224, 120))
        d.point((8, 4), fill=(255, 236, 140))
    elif kind == "coal":
        for (cx, cy, r) in [(5, 10, 3), (10, 11, 3), (8, 6, 3)]:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(58, 56, 62), outline=(30, 28, 32))
        d.point((4, 9), fill=(120, 118, 126)); d.point((9, 5), fill=(140, 138, 146)); d.point((9, 10), fill=(104, 102, 110))
    elif kind == "steel":
        for i, y in enumerate([10, 7, 4]):
            d.polygon([(3, y + 3), (11, y + 3), (13, y), (5, y)], fill=(154, 166, 180), outline=(84, 94, 108))
            d.line([5, y + 1, 12, y + 1], fill=(196, 208, 222))
    elif kind == "fish":
        d.ellipse([2, 5, 11, 12], fill=(86, 194, 200), outline=(40, 108, 116))
        d.polygon([(10, 8), (14, 4), (14, 13)], fill=(86, 194, 200), outline=(40, 108, 116))
        d.point((5, 7), fill=(255, 255, 255)); d.point((5, 8), fill=(30, 40, 50))
        d.line([7, 5, 9, 5], fill=(206, 246, 250))
    elif kind == "people":
        d.ellipse([5, 2, 11, 8], fill=(250, 216, 186), outline=(120, 80, 62))
        d.polygon([(4, 15), (5, 9), (11, 9), (12, 15)], fill=(238, 142, 150), outline=(140, 70, 78))
        d.point((7, 5), fill=(60, 44, 36)); d.point((9, 5), fill=(60, 44, 36))
        d.line([7, 7, 9, 7], fill=(180, 120, 100))
    return img

def ui_icon(name):
    S = 18
    img = new(S, S); d = C(img)
    gold = (248, 200, 72); gold_d = (176, 128, 32); gold_l = (255, 232, 150)
    ink = (58, 40, 28)
    if name == "coin":
        d.ellipse([1, 1, 16, 16], fill=gold_d, outline=ink)
        d.ellipse([3, 3, 14, 14], fill=gold)
        d.ellipse([5, 4, 11, 9], fill=gold_l)
        d.rectangle([7, 5, 10, 12], fill=(198, 144, 40))
        d.rectangle([6, 6, 11, 8], fill=(198, 144, 40))
    elif name == "star":
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            r = 8 if i % 2 == 0 else 3.6
            pts.append((9 + math.cos(a) * r, 9 + math.sin(a) * r))
        d.polygon(pts, fill=gold, outline=ink)
        d.polygon([(9, 3), (11, 8), (9, 9), (7, 8)], fill=gold_l)
    elif name == "clock":
        d.ellipse([1, 1, 16, 16], fill=(246, 240, 222), outline=ink)
        d.ellipse([3, 3, 14, 14], fill=(255, 250, 234))
        d.line([9, 5, 9, 10], fill=ink); d.line([9, 10, 12, 11], fill=(196, 88, 60))
    elif name in ("pause", "play", "ff"):
        if name == "pause":
            d.rectangle([4, 3, 7, 14], fill=ink); d.rectangle([11, 3, 14, 14], fill=ink)
        elif name == "play":
            d.polygon([(5, 3), (15, 9), (5, 15)], fill=ink)
        else:
            d.polygon([(2, 3), (9, 9), (2, 15)], fill=ink)
            d.polygon([(9, 3), (16, 9), (9, 15)], fill=ink)
    elif name == "hammer":
        d.line([4, 15, 11, 6], fill=(160, 116, 66)); d.line([6, 15, 13, 6], fill=(120, 84, 46))
        d.polygon([(9, 2), (16, 5), (13, 9), (7, 6)], fill=(140, 148, 158), outline=ink)
        d.line([10, 3, 14, 5], fill=(190, 198, 208))
    elif name == "trash":
        d.rectangle([3, 5, 14, 15], fill=(206, 218, 222), outline=ink)
        d.rectangle([2, 3, 15, 5], fill=(150, 160, 166), outline=ink)
        d.line([7, 2, 10, 2], fill=ink); d.line([6, 7, 6, 13], fill=(120, 136, 142)); d.line([9, 7, 9, 13], fill=(120, 136, 142)); d.line([12, 7, 12, 13], fill=(120, 136, 142))
    elif name == "train":
        d.rectangle([2, 5, 15, 13], fill=(198, 74, 58), outline=ink)
        d.rectangle([3, 2, 8, 8], fill=(150, 42, 34), outline=ink)
        d.rectangle([4, 3, 6, 5], fill=(200, 236, 246))
        d.rectangle([10, 6, 14, 12], fill=(90, 86, 88))
        d.ellipse([3, 11, 7, 15], fill=(56, 52, 54)); d.ellipse([11, 11, 15, 15], fill=(56, 52, 54))
        d.rectangle([1, 13, 16, 15], fill=(96, 74, 50))
    elif name == "wagon":
        d.rectangle([2, 5, 15, 13], fill=(158, 120, 76), outline=ink)
        d.rectangle([4, 7, 13, 11], fill=(226, 186, 76), outline=(150, 110, 40))
        d.ellipse([4, 12, 8, 16], fill=(56, 52, 54)); d.ellipse([10, 12, 14, 16], fill=(56, 52, 54))
    elif name == "sound":
        d.polygon([(2, 7), (6, 7), (10, 3), (10, 15), (6, 11), (2, 11)], fill=(90, 80, 70), outline=ink)
        d.arc([9, 4, 17, 14], -60, 60, fill=(90, 80, 70))
    elif name == "soundoff":
        d.polygon([(2, 7), (6, 7), (10, 3), (10, 15), (6, 11), (2, 11)], fill=(120, 110, 100), outline=ink)
        d.line([12, 6, 16, 12], fill=(196, 88, 60)); d.line([16, 6, 12, 12], fill=(196, 88, 60))
    elif name == "close":
        d.line([4, 4, 14, 14], fill=ink); d.line([14, 4, 4, 14], fill=ink)
        d.line([5, 4, 14, 13], fill=(150, 132, 110)); d.line([13, 4, 4, 13], fill=(150, 132, 110))
    elif name == "gear":
        d.ellipse([4, 4, 14, 14], fill=(140, 146, 156), outline=ink)
        d.ellipse([7, 7, 11, 11], fill=(230, 236, 242), outline=ink)
        for a in range(0, 360, 45):
            x = 9 + math.cos(math.radians(a)) * 7; y = 9 + math.sin(math.radians(a)) * 7
            d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=(140, 146, 156))
    elif name == "ledger":
        d.rectangle([2, 2, 15, 15], fill=(240, 228, 198), outline=ink)
        d.line([5, 2, 5, 15], fill=(176, 120, 82))
        for y in range(5, 14, 3):
            d.line([7, y, 13, y], fill=(150, 130, 100))
    elif name == "arrow":
        d.line([3, 13, 13, 4], fill=(250, 240, 210))
        d.polygon([(13, 4), (8, 5), (12, 9)], fill=(250, 240, 210))
    elif name == "switch":
        d.line([3, 14, 14, 4], fill=(90, 80, 70)); d.line([4, 14, 15, 4], fill=(150, 140, 124))
        d.ellipse([2, 12, 6, 16], fill=(196, 88, 60), outline=ink)
    return img

def cloud():
    W, H = 64, 28
    img = new(W, H); d = C(img)
    for (cx, cy, r) in [(16, 18, 10), (28, 14, 12), (42, 18, 9), (52, 20, 6)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 235))
    d.ellipse([18, 14, 40, 24], fill=(255, 255, 255, 240))
    return img

def bush(p, rng):
    img = new(T, T); d = C(img)
    d.rectangle([0, 0, T - 1, T - 1], fill=p["g1"])
    d.ellipse([8, 20, 26, 30], fill=p["tree2"], outline=OUTLINE)
    d.ellipse([9, 19, 24, 28], fill=p["tree"])
    d.ellipse([10, 17, 18, 24], fill=p["tree3"])
    return img

def generate():
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(2026)
    manifest = {}
    per_biome = ["grass1", "grass2", "grass3", "forest", "forest2", "rock", "rock2", "water1", "water2", "bush"]
    for name, p in BIOMES.items():
        r = random.Random(hash(name) & 0xffff)
        tiles = {
            "grass1": grass_tile(p, 0, random.Random(11)),
            "grass2": grass_tile(p, 1, random.Random(12)),
            "grass3": grass_tile(p, 2, random.Random(13)),
            "forest": tree_round(p, random.Random(21)) if not p["snow"] else pine(p, random.Random(21)),
            "forest2": pine(p, random.Random(22)) if p["snow"] else tree_round(p, random.Random(22), big=False),
            "rock": rock_tile(p, random.Random(31)),
            "rock2": rock_tile(p, random.Random(32), big=False),
            "water1": water_frame(p, 0),
            "water2": water_frame(p, 1),
            "bush": bush(p, random.Random(41)),
        }
        for k, im in tiles.items():
            im.save(os.path.join(OUT, f"t_{name}_{k}.png"))
            manifest[f"t_{name}_{k}"] = f"t_{name}_{k}.png"

    for key, fn in STATIONS.items():
        im = fn()
        im.save(os.path.join(OUT, f"st_{key}.png"))
        manifest[f"st_{key}"] = f"st_{key}.png"

    for facing, im in rot4(loco("e")).items():
        im.save(os.path.join(OUT, f"loco_{facing}.png")); manifest[f"loco_{facing}"] = f"loco_{facing}.png"
        im2 = loco("e", True).rotate({"e": 0, "s": -90, "w": 180, "n": 90}[facing], expand=True)
        im2.save(os.path.join(OUT, f"loco_x_{facing}.png")); manifest[f"loco_x_{facing}"] = f"loco_x_{facing}.png"

    for kind in ["empty", "wheat", "coal", "steel", "fish", "people", "log"]:
        for facing, im in rot4(wagon(kind)).items():
            im.save(os.path.join(OUT, f"wagon_{kind}_{facing}.png")); manifest[f"wagon_{kind}_{facing}"] = f"wagon_{kind}_{facing}.png"

    for kind in ["wheat", "coal", "steel", "fish", "people"]:
        im = cargo_icon(kind)
        im.save(os.path.join(OUT, f"cargo_{kind}.png")); manifest[f"cargo_{kind}"] = f"cargo_{kind}.png"

    for name in ["coin", "star", "clock", "pause", "play", "ff", "hammer", "trash", "train", "wagon",
                 "sound", "soundoff", "close", "gear", "ledger", "arrow", "switch"]:
        im = ui_icon(name)
        im.save(os.path.join(OUT, f"ui_{name}.png")); manifest[f"ui_{name}"] = f"ui_{name}.png"

    cloud().save(os.path.join(OUT, "cloud.png")); manifest["cloud"] = "cloud.png"

    # 키 아트는 생성 이미지가 있으면 webp로
    key = os.path.join(RAW, "key_title.png")
    if os.path.exists(key):
        Image.open(key).convert("RGB").save(os.path.join(OUT, "key_title.webp"), "WEBP", quality=82, method=6)

    # 미리보기 시트 (검수용)
    sheet = Image.new("RGBA", (8 * 40 + 8, 2 * 40 + 300), (240, 236, 224, 255))
    x = 4; y = 4
    for name in per_biome:
        for b in BIOMES:
            k = f"t_{b}_{name}" if f"t_{b}_{name}" in manifest else None
            if k:
                im = Image.open(os.path.join(OUT, manifest[k])).resize((72, 72), Image.NEAREST)
                sheet.paste(im, (x, y), im)
                x += 76
                if x > sheet.width - 76: x = 4; y += 76
    for key2 in [k for k in manifest if k.startswith(("st_", "loco", "wagon_", "cargo_", "ui_"))]:
        im = Image.open(os.path.join(OUT, manifest[key2]))
        sc = 2 if im.size[0] <= 34 else 1
        im = im.resize((im.size[0] * sc, im.size[1] * sc), Image.NEAREST)
        if y + im.size[1] > sheet.height:
            break
        sheet.paste(im, (x, y), im)
        x += im.size[0] + 8
        if x > sheet.width - im.size[0]:
            x = 4; y += 60
    sheet.save(os.path.join(ROOT, "art_sheet.png"))
    print("generated", len(manifest), "assets ->", OUT)

if __name__ == "__main__":
    generate()

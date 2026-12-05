#!/usr/bin/env python3
"""사용된 글자만 남겨 폰트를 서브셋합니다 (로딩 절감). 문구 추가 후 재실행하세요."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
chars = set()
for p in ["src/page.html", "src/data.js", "src/ui.js", "src/game.js", "src/render.js", "src/audio.js", "README.md"]:
    try:
        chars |= set(open(os.path.join(ROOT, p), encoding="utf-8").read())
    except FileNotFoundError:
        pass
# 기본 글자
chars |= set("".join(chr(c) for c in range(0x20, 0x7F)))
chars |= set("가나다라마바사아자차카타파하ㄱㄲㄳㄴㄵㄶㄷㄸㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ")
chars |= set(" !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~°±·×÷–—“”…‰₩←↑→↓≤─■□▲▶▼◀◆◇○●★☆☰♥♪♬⚡✓✕✦✧")
text = "".join(sorted(chars))
open(os.path.join(ROOT, "src/font_chars.txt"), "w", encoding="utf-8").write(text)
print("chars", len(text))
for name in ["Galmuri11.woff2", "Galmuri11-Bold.woff2"]:
    src = os.path.join(ROOT, "src/font_src", name)
    dst = os.path.join(ROOT, "src", name)
    subprocess.run([sys.executable, "-m", "fontTools.subset", src, "--text=" + text,
                    "--layout-features=*", "--flavor=woff2", "--output-file=" + dst], check=True)
    print(name, os.path.getsize(src) // 1024, "KB ->", os.path.getsize(dst) // 1024, "KB")

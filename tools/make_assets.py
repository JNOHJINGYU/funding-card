# -*- coding: utf-8 -*-
"""이미지·연락처 파일 생성 스크립트.  실행:  python tools/make_assets.py [프로필사진경로]
- 프로필 사진을 바꾸려면 새 사진 경로를 넣어 다시 실행하세요. (생략 시 images/profile-source.jpg)
- 메인 이미지는 직접 그린 건축 이미지입니다. 실사 사진으로 바꾸려면
  python tools/make_assets.py --hero 사진경로
"""
import base64, io, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images"
NAVY, GOLD, IVORY = (20, 44, 64), (181, 161, 126), (247, 246, 242)

args = sys.argv[1:]
hero_src = None
if "--hero" in args:
    i = args.index("--hero"); hero_src = args[i + 1]; del args[i:i + 2]
profile_path = Path(args[0]) if args else IMG / "profile-source.jpg"


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def lerp(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def vgrad(size, stops):
    w, h = size
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t0 <= t <= t1:
                col.putpixel((0, y), mix(c0, c1, (t - t0) / (t1 - t0))); break
    return col.resize((w, h))


def facade(canvas, quad, cols, rows, base, lit, seed):
    """quad = 좌상, 우상, 우하, 좌하. 유리 커튼월을 원근에 맞춰 그린다."""
    d = ImageDraw.Draw(canvas)
    tl, tr, br, bl = quad
    rnd = random.Random(seed)
    for r in range(rows):
        v0, v1 = r / rows, (r + 1) / rows
        for c in range(cols):
            u0, u1 = c / cols, (c + 1) / cols
            p = [lerp(lerp(tl, tr, u), lerp(bl, br, u), v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
            shade = mix(base, lit, max(0, min(1, (1 - v0) * .55 + u0 * .25 + rnd.uniform(-.10, .14))))
            if rnd.random() < .035 and v0 > .3:
                shade = mix(shade, GOLD, .55)
            d.polygon(p, fill=shade)
    line = mix(base, (6, 16, 28), .55)
    for r in range(rows + 1):
        v = r / rows
        d.line([lerp(tl, bl, v), lerp(tr, br, v)], fill=line, width=5)
    for c in range(cols + 1):
        u = c / cols
        d.line([lerp(tl, tr, u), lerp(bl, br, u)], fill=line, width=3)


def draw_hero(w, h):
    s = 2
    W, H = w * s, h * s
    im = vgrad((W, H), [(0, (12, 28, 43)), (.5, (38, 66, 90)), (.82, (137, 137, 130)), (1, (196, 179, 145))])
    P = lambda x, y: (x * W, y * H)
    # 뒤편 건물
    facade(im, [P(.34, .56), P(.47, .53), P(.48, 1.02), P(.33, 1.02)], 6, 26, (34, 57, 78), (90, 112, 130), 3)
    facade(im, [P(.88, .40), P(1.02, .43), P(1.03, 1.02), P(.87, 1.02)], 6, 34, (30, 52, 73), (96, 115, 130), 4)
    # 주 타워 (두 면)
    facade(im, [P(.55, .30), P(.73, .20), P(.75, 1.02), P(.49, 1.02)], 9, 44, (22, 45, 66), (86, 116, 140), 1)
    facade(im, [P(.73, .20), P(.84, .31), P(.91, 1.02), P(.75, 1.02)], 6, 44, (44, 70, 93), (176, 170, 150), 2)
    d = ImageDraw.Draw(im)
    d.line([P(.73, .20), P(.75, 1.02)], fill=GOLD, width=3 * s)
    # 좌측 저층부
    facade(im, [P(-.02, .70), P(.17, .66), P(.19, 1.02), P(-.02, 1.02)], 8, 18, (18, 38, 56), (72, 94, 112), 5)
    facade(im, [P(.17, .74), P(.36, .77), P(.37, 1.02), P(.19, 1.02)], 8, 14, (26, 47, 66), (100, 112, 120), 6)
    return im.resize((w, h), Image.LANCZOS)


def hero_image(w, h):
    if hero_src:
        src = ImageOps.exif_transpose(Image.open(hero_src)).convert("RGB")
        return ImageOps.fit(src, (w, h), Image.LANCZOS, centering=(.5, .5))
    return draw_hero(w, h)


def webp(im, name, q=82):
    im.save(IMG / name, "WEBP", quality=q, method=6)


IMG.mkdir(exist_ok=True)
for name, (w, h) in {
    "hero-mobile-750": (750, 600), "hero-mobile-1200": (1200, 960),
    "hero-tablet-1600": (1600, 800),
    "hero-desktop-900": (900, 800), "hero-desktop-1500": (1500, 1334),
}.items():
    webp(hero_image(w, h), name + ".webp")
hero_image(1200, 960).save(IMG / "hero-fallback.jpg", quality=84, optimize=True, progressive=True)

# ── 프로필 ─────────────────────────────────────────
photo = ImageOps.exif_transpose(Image.open(profile_path)).convert("RGB")
pw, ph = photo.size
if profile_path != IMG / "profile-source.jpg":
    keep = photo.copy(); keep.thumbnail((1600, 2000), Image.LANCZOS)
    keep.save(IMG / "profile-source.jpg", quality=90)


def square(cx, top, side):
    s = int(side * pw)
    x = int(cx * pw - s / 2); y = int(top * ph)
    return photo.crop((x, y, x + s, y + s))


face = square(.505, .06, .56)
for n in (240, 480):
    webp(face.resize((n, n), Image.LANCZOS), f"profile-{n}.webp", 84)
face.resize((480, 480), Image.LANCZOS).save(IMG / "profile-480.jpg", quality=86)

# ── 파비콘 ─────────────────────────────────────────
ic = Image.new("RGB", (180, 180), NAVY)
d = ImageDraw.Draw(ic)


def font(size, bold=False, weight=None):
    var = Path("C:/Windows/Fonts/NotoSansKR-VF.ttf")
    if var.exists():
        f = ImageFont.truetype(str(var), size)
        f.set_variation_by_axes([weight or (700 if bold else 400)])
        return f
    return ImageFont.truetype("C:/Windows/Fonts/" + ("malgunbd.ttf" if bold else "malgun.ttf"), size)


d.text((90, 86), "노", font=font(96, True), fill=IVORY, anchor="mm")
d.rectangle((62, 148, 118, 152), fill=GOLD)
ic.save(IMG / "icon-180.png")

# ── OG 이미지 1200x630 ────────────────────────────
og = Image.new("RGB", (1200, 630), NAVY)
panel_w = 470
portrait = ImageOps.fit(photo, (panel_w, 630), Image.LANCZOS, centering=(.5, .2))
mask = Image.new("L", (panel_w, 630), 255)
md = ImageDraw.Draw(mask)
for x in range(90):
    md.line([(x, 0), (x, 630)], fill=int(255 * (x / 90) ** 1.4))
og.paste(portrait, (1200 - panel_w, 0), mask)
d = ImageDraw.Draw(og)
L = 80
d.text((L, 78), "(주)고려경영연구소", font=font(30, weight=600), fill=GOLD)
d.text((L, 150), "오늘의 자금조달,", font=font(66, True), fill=IVORY)
d.text((L, 238), "내일의 성장까지.", font=font(66, True), fill=IVORY)
d.rectangle((L, 370, L + 56, 373), fill=GOLD)
x = L
for text, f, gap in (("노진규", font(52, True), 14), ("팀장", font(28, weight=600), 26),
                     ("기업자금 컨설턴트", font(28, weight=500), 0)):
    d.text((x, 462), text, font=f, fill=IVORY if gap else (214, 219, 224), anchor="ls")
    x += d.textlength(text, font=f) + gap
d.text((L, 500), "010-7299-7404", font=font(40, weight=600), fill=IVORY)
og.save(IMG / "og-image.jpg", quality=90, optimize=True)

# ── VCard ─────────────────────────────────────────
buf = io.BytesIO()
face.resize((320, 320), Image.LANCZOS).save(buf, "JPEG", quality=80)


def fold(line):
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode("utf-8")) > 74:
            out.append(cur); cur = " "
        cur += ch
    out.append(cur)
    return "\r\n".join(out)


vcf = [
    "BEGIN:VCARD", "VERSION:3.0",
    "N;CHARSET=UTF-8:노;진규;;;", "FN;CHARSET=UTF-8:노진규",
    "ORG;CHARSET=UTF-8:(주)고려경영연구소",
    "TITLE;CHARSET=UTF-8:팀장 · 기업자금 컨설턴트",
    "TEL;TYPE=CELL,VOICE:010-7299-7404",
    "URL:https://blog.naver.com/goldclass80",
    "NOTE;CHARSET=UTF-8:블로그: 실로암 기업금융",
    "PHOTO;ENCODING=b;TYPE=JPEG:" + base64.b64encode(buf.getvalue()).decode(),
    "END:VCARD",
]
(ROOT / "nohjingyu.vcf").write_bytes(("\r\n".join(map(fold, vcf)) + "\r\n").encode("utf-8"))
print("done")

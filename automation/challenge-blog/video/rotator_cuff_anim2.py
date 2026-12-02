"""회전근개 4개 근육 설명 영상(해부 그림 버전).

해부 그림(assets/rotator_cuff_gpt.png, 원장님이 ChatGPT로 만든 그림) 위에서 근육을 하나씩 빛나게 하고,
움직임 방향은 오른쪽 위 화살표로 보여준다. 첫 버전(rotator_cuff_anim.py)은 도형 사람이 어색해서 바꿨다.

사용: automation/naver-blog/.venv/bin/python rotator_cuff_anim2.py <출력.mp4> [--still 장면번호 초 출력.png]
근거: 극상근=외전 시작(처음 약 15~30도), 극하근=주된 외회전, 소원근=외회전 보조, 견갑하근=내회전 (StatPearls NBK441844)
"""
import math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "assets"))
from rotator_cuff_masks import MASKS  # noqa: E402

W = H = 1080
FPS = 30
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
fk = lambda s, b=True: ImageFont.truetype(FONT, s, index=6 if b else 2)
fe = lambda s: ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", s)
GREEN, DARK, GRAY, BG = (46, 125, 91), (34, 34, 34), (110, 110, 110), (247, 246, 243)
COL = {"극상근": (255, 150, 40), "극하근": (20, 190, 170), "소원근": (255, 205, 40), "견갑하근": (140, 110, 255)}

SRC = Image.open(os.path.join(HERE, "assets", "rotator_cuff_gpt.png")).convert("RGB")
PANEL = {"앞": (0, 0, 887, 887), "뒤": (887, 0, 1774, 887)}
IMG_Y, IMG_S = 150, 720  # 그림 칸 위치와 크기

SCENES = [  # 종류, 길이(초), 근육, 칸, 움직임, 제목 영어, 설명 두 줄
    ("intro", 3.2),
    ("muscle", 5.5, "극상근", "뒤", "abd", "Supraspinatus", "팔을 옆으로 들어 올리기 시작할 때 일해요", "처음 약 15~30도까지 주로 일하고, 그 뒤는 삼각근이 이어받아요"),
    ("muscle", 5.0, "극하근", "뒤", "ext", "Infraspinatus", "팔을 몸에 붙인 채 바깥으로 돌릴 때 일해요", "바깥돌림을 가장 크게 담당하는 근육이에요"),
    ("muscle", 5.0, "소원근", "뒤", "ext", "Teres minor", "극하근을 도와 팔을 바깥으로 돌려요", "극하근 바로 아래에서 함께 일해요"),
    ("muscle", 5.5, "견갑하근", "앞", "int", "Subscapularis", "팔을 안쪽(배 쪽)으로 돌릴 때 일해요", "회전근개 네 근육 중 안으로 돌리는 근육은 견갑하근뿐이에요"),
    ("outro", 4.0),
]
FADE = 0.45  # 장면 앞뒤 페이드(초)


def ease(t):
    t = max(0.0, min(1.0, t)); return 0.5 - 0.5 * math.cos(math.pi * t)


def mask_img(names, offset, blur):
    m = Image.new("L", SRC.size, 0); d = ImageDraw.Draw(m)
    for n in names:
        d.polygon(MASKS[n], fill=255)
    m = m.crop(offset)
    return m.filter(ImageFilter.GaussianBlur(blur))


_cache = {}
def layers(muscle, side):
    key = (muscle, side)
    if key in _cache: return _cache[key]
    box = PANEL[side]
    base = SRC.crop(box)
    dim = ImageEnhance.Brightness(ImageEnhance.Color(base).enhance(0.45)).enhance(0.72)
    tint = Image.blend(ImageEnhance.Brightness(base).enhance(1.12), Image.new("RGB", base.size, COL[muscle]), 0.28)
    names = [muscle] + (["극상근_앞"] if muscle == "극상근" and side == "앞" else [])
    m = mask_img(names, box, 4)
    glow = mask_img(names, box, 28)
    # 근육 중심(확대 기준점)
    xs = [p[0] - box[0] for n in names for p in MASKS[n]]; ys = [p[1] for n in names for p in MASKS[n]]
    c = (sum(xs) / len(xs), sum(ys) / len(ys))
    _cache[key] = (base, dim, tint, m, glow, c)
    return _cache[key]


def panel_frame(muscle, side, inten, zoom):
    base, dim, tint, m, glow, c = layers(muscle, side)
    out = Image.composite(tint, Image.blend(base, dim, min(1, inten * 1.2)), m.point(lambda v: int(v * inten)))
    gl = Image.new("RGB", base.size, COL[muscle])
    out = Image.composite(gl, out, glow.point(lambda v: int(v * 0.45 * inten)))
    out = Image.composite(tint, out, m.point(lambda v: int(v * inten)))
    # 근육 쪽으로 천천히 확대(가운데에서 시작해 근육 중심으로 옮겨 간다)
    s = 887 / zoom
    k = min(1.0, (zoom - 1) / 0.08)
    cx = 443.5 + (c[0] - 443.5) * k; cy = 443.5 + (c[1] - 443.5) * k
    x0 = min(max(cx - s / 2, 0), 887 - s); y0 = min(max(cy - s / 2, 0), 887 - s)
    return out.crop((int(x0), int(y0), int(x0 + s), int(y0 + s))).resize((IMG_S, IMG_S), Image.LANCZOS)


def arrow_icon(d, kind, p):
    """오른쪽 위 움직임 아이콘. p(0~1)만큼 화살표가 그려진다."""
    cx, cy, r = 935, 290, 72
    d.ellipse([cx - 105, cy - 105, cx + 105, cy + 105], fill=(255, 255, 255), outline=(220, 220, 220), width=3)
    col = DARK
    if kind == "abd":
        # 어깨에서 팔이 옆으로 올라가는 모습(선) + 호 화살표
        ang = math.radians(90 * ease(p))
        sx, sy = cx + 18, cy - 40
        ex, ey = sx - 85 * math.sin(ang), sy + 85 * math.cos(ang)
        d.line([(sx, sy), (ex, ey)], fill=(200, 160, 120), width=14)
        d.ellipse([sx - 12, sy - 12, sx + 12, sy + 12], fill=(200, 160, 120))
        if p > 0.05:
            d.arc([sx - 60, sy - 60, sx + 60, sy + 60], 90, 90 + 90 * ease(p), fill=col, width=5)
        label = "팔 옆으로 들기"
    else:
        # 위에서 본 회전: 타원 위를 도는 화살표
        d.ellipse([cx - r, cy - 30, cx + r, cy + 30], outline=(200, 200, 200), width=4)
        sweep = 200 * ease(p)
        a0, a1 = (110, 110 + sweep) if kind == "ext" else (70 - sweep, 70)
        if sweep > 3:
            d.arc([cx - r, cy - 30, cx + r, cy + 30], a0, a1, fill=col, width=7)
            end = math.radians(a1 if kind == "ext" else a0)
            hx, hy = cx + r * math.cos(end), cy + 30 * math.sin(end)
            d.ellipse([hx - 11, hy - 11, hx + 11, hy + 11], fill=col)
        d.line([(cx, cy - 75), (cx, cy + 50)], fill=(200, 160, 120), width=12)
        label = "팔 바깥으로 돌리기" if kind == "ext" else "팔 안으로 돌리기"
    d.text((cx, cy + 135), label, font=fk(28), fill=DARK, anchor="mm")


def scene_frame(sc, t):
    kind, dur = sc[0], sc[1]
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 12], fill=GREEN)
    if kind in ("intro", "outro"):
        whole = SRC.resize((1040, 520), Image.LANCZOS)
        if kind == "outro":
            # 네 근육을 각자 색으로 동시에 칠한다
            for side, box in PANEL.items():
                seg = SRC.crop(box)
                for n in (["견갑하근", "극상근_앞"] if side == "앞" else ["극상근", "극하근", "소원근"]):
                    c = COL[n.split("_")[0]]
                    m = mask_img([n], box, 4).point(lambda v: int(v * 0.42 * ease(t / 1.2)))
                    seg = Image.composite(Image.new("RGB", (887, 887), c), seg, m)
                whole.paste(seg.resize((520, 520), Image.LANCZOS), (0 if side == "앞" else 520, 0))
        im.paste(whole, (20, 300))
        d.text((20 + 260, 845), "앞에서 본 모습", font=fk(28, False), fill=GRAY, anchor="mm")
        d.text((20 + 780, 845), "뒤에서 본 모습", font=fk(28, False), fill=GRAY, anchor="mm")
        if kind == "intro":
            d.text((W // 2, 130), "회전근개 4개 근육,", font=fk(64), fill=DARK, anchor="mm")
            d.text((W // 2, 215), "어떻게 움직일까요?", font=fk(64), fill=GREEN, anchor="mm")
            d.text((W // 2, 930), "극상근 · 극하근 · 소원근 · 견갑하근", font=fk(34, False), fill=GRAY, anchor="mm")
        else:
            d.text((W // 2, 130), "네 근육이 함께 일해야", font=fk(58), fill=DARK, anchor="mm")
            d.text((W // 2, 210), "어깨가 안정적으로 움직여요", font=fk(58), fill=GREEN, anchor="mm")
            x = 120
            for n in ["극상근", "극하근", "소원근", "견갑하근"]:
                d.rounded_rectangle([x, 905, x + 190, 960], radius=14, fill=(255, 255, 255), outline=COL[n], width=5)
                d.text((x + 95, 932), n, font=fk(30), fill=DARK, anchor="mm"); x += 215
        d.text((W // 2, 1040), "거여동 재활전문필라테스 · 챌린지필라테스", font=fk(24, False), fill=GRAY, anchor="mm")
    else:
        _, dur, muscle, side, move, en, l1, l2 = sc
        num = ["극상근", "극하근", "소원근", "견갑하근"].index(muscle) + 1
        inten = ease(t / 0.9) * (0.88 + 0.12 * math.sin(2 * math.pi * max(0, t - 0.9) / 1.6))
        zoom = 1 + 0.08 * ease(t / dur)
        im.paste(panel_frame(muscle, side, inten, zoom), ((W - IMG_S) // 2 - 60, IMG_Y))
        d.rectangle([(W - IMG_S) // 2 - 60, IMG_Y, (W + IMG_S) // 2 - 60, IMG_Y + IMG_S], outline=(225, 225, 225), width=2)
        d.text(((W - IMG_S) // 2 - 50, IMG_Y + IMG_S - 40), "앞에서 본 모습" if side == "앞" else "뒤에서 본 모습",
               font=fk(24, False), fill=(250, 250, 250))
        d.ellipse([60, 40, 140, 120], fill=COL[muscle])
        d.text((100, 80), str(num), font=fk(46), fill="white", anchor="mm")
        d.text((165, 42), muscle, font=fk(58), fill=DARK)
        d.text((175 + d.textlength(muscle, font=fk(58)) + 14, 64), en, font=fe(36), fill=GRAY)
        arrow_icon(d, move, max(0, (t - 0.6) / 2.2) % 1.0 if t < 3.4 else 1.0)
        d.rounded_rectangle([60, 900, W - 60, 1050], radius=24, fill=(255, 255, 255), outline=COL[muscle], width=4)
        d.text((W // 2, 950), l1, font=fk(38), fill=DARK, anchor="mm")
        d.text((W // 2, 1005), l2, font=fk(28, False), fill=GRAY, anchor="mm")
    # 장면 앞뒤 페이드
    a = min(1.0, t / FADE, (dur - t) / FADE)
    if a < 1:
        im = Image.blend(Image.new("RGB", (W, H), BG), im, max(0.0, a))
    return im


def main():
    out = sys.argv[1]
    if "--still" in sys.argv:
        i = sys.argv.index("--still")
        scene_frame(SCENES[int(sys.argv[i + 1])], float(sys.argv[i + 2])).save(out)
        return
    ff = subprocess.Popen(["/opt/local/bin/ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "19", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for sc in SCENES:
        for f in range(int(sc[1] * FPS)):
            ff.stdin.write(scene_frame(sc, f / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    print("saved", out)


if __name__ == "__main__":
    main()

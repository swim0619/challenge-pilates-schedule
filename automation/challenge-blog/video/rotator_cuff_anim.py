"""회전근개 4개 근육의 움직임을 보여주는 짧은 애니메이션(mp4)을 만든다.

사용: automation/naver-blog/.venv/bin/python rotator_cuff_anim.py <출력.mp4> [--still 장면번호 초]
  --still 은 확인용으로 한 장면의 한 프레임만 PNG 로 저장한다.

근육 작용 근거(2026-12-02 확인):
- 극상근: 외전(팔을 옆으로 들기) 시작, 처음 약 15~30도 (StatPearls NBK441844 / NBK534836)
- 극하근: 팔을 옆에 둔 자세의 주된 외회전근, 소원근: 외회전 보조
- 견갑하근: 내회전 (회전근개 중 유일한 내회전근)
"""
import math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W = H = 1080
FPS = 30
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
EN = "/System/Library/Fonts/Supplemental/Arial.ttf"
fk = lambda s, b=True: ImageFont.truetype(FONT, s, index=6 if b else 2)
fe = lambda s: ImageFont.truetype(EN, s)

GREEN, DARK, GRAY, BG = (46, 125, 91), (34, 34, 34), (110, 110, 110), (250, 248, 244)
SKIN, SKIN_E, HAIR = (240, 205, 175), (200, 160, 130), (70, 55, 45)
MUS = {"극상근": (231, 90, 60), "극하근": (32, 150, 135), "소원근": (225, 160, 30), "견갑하근": (110, 85, 210)}
PALE = (225, 214, 205)

SCENES = [  # (종류, 길이 초)
    ("intro", 3.0), ("supra", 6.5), ("infra", 6.0), ("teres", 6.0), ("subscap", 6.0), ("outro", 3.5),
]


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def motion(t, dur):
    """0 → 1 → 0 로 움직이되 처음·끝·꼭대기에서 잠깐 멈춘다."""
    p = t / dur
    if p < 0.12: return 0.0
    if p < 0.45: return ease((p - 0.12) / 0.33)
    if p < 0.58: return 1.0
    if p < 0.9: return 1 - ease((p - 0.58) / 0.32)
    return 0.0


def header(d, num, ko, en, line1, line2):
    d.rectangle([0, 0, W, 14], fill=GREEN)
    d.ellipse([60, 50, 140, 130], fill=GREEN)
    d.text((100, 90), str(num), font=fk(46), fill="white", anchor="mm")
    d.text((165, 52), ko, font=fk(58), fill=DARK)
    d.text((170 + d.textlength(ko, font=fk(58)) + 18, 74), en, font=fe(36), fill=GRAY)
    d.rounded_rectangle([60, 905, W - 60, 1040], radius=24, fill=(255, 255, 255), outline=(225, 225, 225), width=2)
    d.text((W // 2, 945), line1, font=fk(38), fill=DARK, anchor="mm")
    d.text((W // 2, 1000), line2, font=fk(28, False), fill=GRAY, anchor="mm")


def band(d, pts, color, width, act):
    """근육 띠. act(0~1)가 클수록 진하고 빛난다."""
    col = mix(PALE, color, 0.25 + 0.75 * act)
    if act > 0.05:
        glow = mix(BG, color, 0.35 * act)
        d.line(pts, fill=glow, width=int(width + 26 * act), joint="curve")
    d.line(pts, fill=col, width=width, joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = width // 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def curve(p0, p1, p2, n=14):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / n for i in range(n + 1)]]


def front_view(d, theta_deg, act):
    """앞에서 본 모습: 오른쪽 어깨(화면 왼쪽)를 옆으로 들어 올린다."""
    J = (430, 470)
    # 몸통·목·머리
    d.rounded_rectangle([450, 440, 830, 900], radius=70, fill=SKIN, outline=SKIN_E, width=3)
    d.rectangle([600, 330, 680, 450], fill=SKIN, outline=SKIN_E, width=3)
    d.ellipse([560, 170, 720, 350], fill=SKIN, outline=SKIN_E, width=3)
    d.chord([560, 165, 720, 330], 180, 360, fill=HAIR)
    # 반대쪽 팔(움직이지 않음)
    d.line([(850, 480), (870, 820)], fill=SKIN_E, width=78); d.line([(850, 480), (870, 820)], fill=SKIN, width=72)
    # 움직이는 팔
    th = math.radians(theta_deg)
    u = (-math.sin(th), math.cos(th))
    L = 360
    E = (J[0] + u[0] * L, J[1] + u[1] * L)
    d.line([J, E], fill=SKIN_E, width=84); d.line([J, E], fill=SKIN, width=78)
    d.ellipse([E[0] - 40, E[1] - 40, E[0] + 40, E[1] + 40], fill=SKIN, outline=SKIN_E, width=3)
    d.ellipse([J[0] - 52, J[1] - 52, J[0] + 52, J[1] + 52], fill=SKIN, outline=SKIN_E, width=3)
    # 극상근: 어깨 위(날개뼈 위쪽)에서 위팔뼈 머리 꼭대기로
    n = (-math.cos(th), -math.sin(th))  # 팔 바깥쪽 방향
    att = (J[0] + 30 * n[0] - 30 * u[0], J[1] + 30 * n[1] - 30 * u[1])
    band(d, curve((640, 450), (520, 405), att), MUS["극상근"], 30, act)
    # 각도 표시
    if theta_deg > 3:
        d.arc([J[0] - 150, J[1] - 150, J[0] + 150, J[1] + 150], 90, 90 + theta_deg, fill=GRAY, width=4)
        d.text((J[0] - 95, J[1] + 165), f"{int(round(theta_deg))}°", font=fe(34), fill=GRAY, anchor="mm")


def top_view(d, phi_deg, acts):
    """위에서 내려다본 모습: 팔꿈치를 90도 굽혀 몸에 붙이고 아래팔을 바깥/안으로 돌린다."""
    d.text((W // 2, 190), "위에서 내려다본 모습", font=fk(30, False), fill=GRAY, anchor="mm")
    d.text((W // 2, 290), "등 쪽", font=fk(30), fill=GRAY, anchor="mm")
    d.text((W // 2, 860), "가슴 쪽(앞)", font=fk(30), fill=GRAY, anchor="mm")
    # 어깨·몸통 윤곽(위에서 보면 넓적한 타원), 머리는 가운데
    d.rounded_rectangle([250, 440, 1030, 600], radius=80, fill=SKIN, outline=SKIN_E, width=3)
    d.ellipse([665, 455, 795, 585], fill=HAIR)  # 머리 정수리(오른쪽으로 비켜 근육을 가리지 않게)
    # 날개뼈(등 쪽)
    d.line([(395, 452), (545, 447)], fill=(215, 200, 175), width=16)
    d.text((470, 415), "날개뼈", font=fk(24, False), fill=GRAY, anchor="mm")
    J = (330, 520)
    # 근육(팔보다 먼저 그려 어깨 아래로 지나가게)
    band(d, curve((540, 458), (440, 432), (J[0] - 5, J[1] - 42)), MUS["극하근"], 30, acts.get("극하근", 0))
    band(d, curve((515, 482), (430, 478), (J[0] - 36, J[1] - 24)), MUS["소원근"], 20, acts.get("소원근", 0))
    band(d, curve((540, 500), (450, 565), (J[0] + 14, J[1] + 44)), MUS["견갑하근"], 28, acts.get("견갑하근", 0))
    # 위팔(아래로 늘어뜨려 위에서는 동그랗게 보임) + 아래팔
    ph = math.radians(phi_deg)
    v = (-math.sin(ph), math.cos(ph))
    L = 300
    Hd = (J[0] + v[0] * L, J[1] + v[1] * L)
    d.line([J, Hd], fill=SKIN_E, width=70); d.line([J, Hd], fill=SKIN, width=64)
    d.ellipse([Hd[0] - 36, Hd[1] - 36, Hd[0] + 36, Hd[1] + 36], fill=SKIN, outline=SKIN_E, width=3)
    d.ellipse([J[0] - 50, J[1] - 50, J[0] + 50, J[1] + 50], fill=SKIN, outline=SKIN_E, width=3)
    # 회전 방향 화살표
    if abs(phi_deg) > 3:
        a0, a1 = (90, 90 + phi_deg) if phi_deg > 0 else (90 + phi_deg, 90)
        d.arc([J[0] - 230, J[1] - 230, J[0] + 230, J[1] + 230], a0, a1, fill=GRAY, width=5)
        word = "바깥으로 돌리기" if phi_deg > 0 else "안으로 돌리기"
        d.text((J[0] + (-40 if phi_deg > 0 else 210), 800), word, font=fk(30), fill=GRAY, anchor="mm")


def legend(d, names):
    x = 640
    for i, nm in enumerate(names):
        y = 300 + i * 70
        d.rounded_rectangle([x + 140, y, x + 380, y + 52], radius=14, fill=(255, 255, 255), outline=MUS[nm], width=4)
        d.text((x + 165, y + 26), nm, font=fk(30), fill=DARK, anchor="lm")


def frame(kind, t, dur):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    if kind == "intro":
        d.rectangle([0, 0, W, 14], fill=GREEN)
        d.text((W // 2, 430), "회전근개 4개 근육,", font=fk(70), fill=DARK, anchor="mm")
        d.text((W // 2, 530), "어떻게 움직일까요?", font=fk(70), fill=GREEN, anchor="mm")
        d.text((W // 2, 650), "극상근 · 극하근 · 소원근 · 견갑하근", font=fk(36, False), fill=GRAY, anchor="mm")
        d.text((W // 2, 1020), "거여동 재활전문필라테스 · 챌린지필라테스", font=fk(26, False), fill=GRAY, anchor="mm")
        return im
    if kind == "outro":
        d.rectangle([0, 0, W, 14], fill=GREEN)
        d.text((W // 2, 450), "네 근육이 함께 일해야", font=fk(62), fill=DARK, anchor="mm")
        d.text((W // 2, 545), "어깨가 안정적으로 움직여요", font=fk(62), fill=GREEN, anchor="mm")
        d.text((W // 2, 670), "어깨가 아프다면 먼저 정확한 진단을 받아보세요", font=fk(32, False), fill=GRAY, anchor="mm")
        d.text((W // 2, 1020), "거여동 재활전문필라테스 · 챌린지필라테스", font=fk(26, False), fill=GRAY, anchor="mm")
        return im
    m = motion(t, dur)
    if kind == "supra":
        theta = 90 * m
        # 처음 약 30도까지 가장 크게 일하고, 그 뒤엔 삼각근이 이어받는다
        act = 0.15 if theta < 1 else (1.0 if theta <= 30 else max(0.35, 1 - (theta - 30) / 60 * 0.65))
        front_view(d, theta, act)
        header(d, 1, "극상근", "Supraspinatus", "팔을 옆으로 들어 올리기 시작할 때 일해요",
               "처음 약 15~30도까지 주로 일하고, 그 뒤는 삼각근이 이어받아요")
    elif kind in ("infra", "teres"):
        phi = 60 * m
        a = 0.15 + 0.85 * min(1, m * 1.6)
        acts = {"극하근": a if kind == "infra" else a * 0.45, "소원근": a if kind == "teres" else a * 0.45}
        top_view(d, phi, acts)
        if kind == "infra":
            header(d, 2, "극하근", "Infraspinatus", "팔을 몸에 붙인 채 바깥으로 돌릴 때 일해요",
                   "바깥돌림을 가장 크게 담당하는 근육이에요")
        else:
            header(d, 3, "소원근", "Teres minor", "극하근을 도와 팔을 바깥으로 돌려요",
                   "극하근 아래쪽에서 함께 일해요")
        legend(d, ["극하근", "소원근"])
    elif kind == "subscap":
        phi = -60 * m
        a = 0.15 + 0.85 * min(1, m * 1.6)
        top_view(d, phi, {"견갑하근": a})
        header(d, 4, "견갑하근", "Subscapularis", "팔을 안쪽(배 쪽)으로 돌릴 때 일해요",
               "회전근개 네 근육 중 안으로 돌리는 근육은 견갑하근뿐이에요")
        legend(d, ["견갑하근"])
    return im


def main():
    out = sys.argv[1]
    if "--still" in sys.argv:
        i = sys.argv.index("--still")
        k, t = SCENES[int(sys.argv[i + 1])][0], float(sys.argv[i + 2])
        frame(k, t, dict(SCENES)[k]).save(out)
        return
    ff = subprocess.Popen(["/opt/local/bin/ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "20", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for kind, dur in SCENES:
        n = int(dur * FPS)
        for f in range(n):
            ff.stdin.write(frame(kind, f / FPS, dur).tobytes())
    ff.stdin.close(); ff.wait()
    print("saved", out)


if __name__ == "__main__":
    main()

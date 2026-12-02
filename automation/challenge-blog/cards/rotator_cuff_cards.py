"""회전근개 글 카드뉴스 3장(1080x1080).

색(2026-12-02 원장님 지정): 연노랑·연분홍·연회색·연보라(바탕, 칸마다 돌아가며) + 흰색.
빨강은 글씨 강조에만 쓴다(띠·이름표·아이콘 바탕에 쓰면 이상하다고 함).
사용: automation/naver-blog/.venv/bin/python rotator_cuff_cards.py <출력폴더>
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
fk = lambda s, b=True: ImageFont.truetype(FONT, s, index=6 if b else 2)
RED = (220, 38, 38)
YELLOW, PINK, GRAY_L, LAVENDER = (255, 246, 204), (253, 226, 230), (238, 238, 238), (234, 228, 247)
PASTEL = [YELLOW, PINK, GRAY_L, LAVENDER]
DARK, GRAY = (34, 34, 34), (110, 110, 110)
W = 1080


def base(title, sub):
    im = Image.new("RGB", (W, W), "white"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 18], fill=LAVENDER)
    d.text((W // 2, 112), title, font=fk(58), fill=DARK, anchor="mm")
    d.text((W // 2, 182), sub, font=fk(32, False), fill=GRAY, anchor="mm")
    d.text((W // 2, W - 50), "거여동 재활전문필라테스 · 챌린지필라테스", font=fk(26, False), fill=GRAY, anchor="mm")
    return im, d


def wrap(d, text, font, width):
    lines, cur = [], ""
    for w in text.split(" "):
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) > width and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + [cur]


def check(d, cx, cy, r=17):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="white", outline=(190, 190, 190), width=2)
    d.line([(cx - 8, cy), (cx - 2, cy + 7), (cx + 9, cy - 7)], fill=DARK, width=4)


def card1(out):
    im, d = base("회전근개, 어깨를 감싸는 4개 근육", "네 힘줄이 위팔뼈 머리를 모자(cuff)처럼 감싸요")
    rows = [("극상근", "팔을 옆으로 들어 올리기 시작"), ("극하근", "팔을 바깥으로 돌리기"),
            ("소원근", "팔을 바깥으로 돌리기"), ("견갑하근", "팔을 안으로 돌리기")]
    y = 250
    for k, (name, act) in enumerate(rows):
        d.rounded_rectangle([90, y, W - 90, y + 150], radius=28, fill=PASTEL[k])
        d.rounded_rectangle([110, y + 25, 330, y + 125], radius=22, fill="white")
        d.text((220, y + 75), name, font=fk(44), fill=DARK, anchor="mm")
        d.text((370, y + 75), act, font=fk(40, False), fill=DARK, anchor="lm")
        y += 175
    d.text((W // 2, y + 25), "큰 힘보다 '섬세하게 붙잡는 힘'이 중요한 근육이에요", font=fk(32), fill=RED, anchor="mm")
    im.save(os.path.join(out, "card1.jpg"), quality=93)


def card2(out):
    im, d = base("회전근개 손상 vs 오십견", "팔이 안 올라갈 때, 이렇게 달라요")
    cols = [("회전근개 손상", PINK, ["내 힘으로는 팔 들기가 어려워요", "다른 사람이 들어주면 올라가요", "팔에 힘이 빠지는 느낌이 있어요"]),
            ("오십견", LAVENDER, ["내 힘으로도 잘 안 올라가요", "다른 사람이 들어줘도 안 올라가요", "어깨 전체가 굳은 느낌이에요"])]
    f = fk(34, False)
    for k, (name, bg, items) in enumerate(cols):
        x0 = 70 + k * 480
        d.rounded_rectangle([x0, 240, x0 + 460, 840], radius=28, fill=bg)
        d.rounded_rectangle([x0 + 30, 270, x0 + 430, 360], radius=22, fill="white")
        d.text((x0 + 230, 315), name, font=fk(42), fill=DARK, anchor="mm")
        yy = 420
        for it in items:
            check(d, x0 + 62, yy + 22)
            for ln in wrap(d, it, f, 330):
                d.text((x0 + 95, yy), ln, font=f, fill=DARK); yy += 48
            yy += 40
    d.rounded_rectangle([70, 870, W - 70, 950], radius=22, fill=YELLOW)
    d.text((W // 2, 910), "※ 부분 파열은 어깨가 굳기도 해요. 정확한 구분은 병원 검사로!", font=fk(30), fill=RED, anchor="mm")
    im.save(os.path.join(out, "card2.jpg"), quality=93)


def card3(out):
    im, d = base("이럴 땐 운동보다 진료가 먼저예요", "하나라도 해당된다면 병원부터 가 보세요")
    items = ["몇 주가 지나도 나아지지 않는 어깨 통증", "밤에 통증 때문에 잠을 못 자요", "옷 입기, 머리 감기가 어려워요", "팔을 드는 힘이 눈에 띄게 약해졌어요"]
    y = 260
    for k, it in enumerate(items):
        d.rounded_rectangle([90, y, W - 90, y + 130], radius=26, fill=PASTEL[k])
        d.ellipse([125, y + 35, 185, y + 95], fill="white")
        d.text((155, y + 65), "!", font=fk(40), fill=RED, anchor="mm")
        d.text((220, y + 65), it, font=fk(40, False), fill=DARK, anchor="lm")
        y += 160
    d.text((W // 2, y + 40), "진단을 받은 뒤, 내 어깨에 맞는 운동으로 관리해요", font=fk(34), fill=RED, anchor="mm")
    im.save(os.path.join(out, "card3.jpg"), quality=93)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    card1(out); card2(out); card3(out)
    print("saved", out)

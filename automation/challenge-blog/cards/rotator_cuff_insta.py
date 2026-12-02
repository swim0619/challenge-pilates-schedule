"""회전근개 글을 인스타그램 캐러셀(1080x1080, 8장)로 만든다.

색: 연한 색 위주로 조화롭게, 빨강은 글씨 강조에만(원장님 규칙). 내용은 블로그 글에서 자료로 확인한 것만 쓴다.
사용: automation/naver-blog/.venv/bin/python rotator_cuff_insta.py <출력폴더> <표지사진> <해부도(이름표 붙은 것)> <카드폴더>
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
fk = lambda s, b=True: ImageFont.truetype(FONT, s, index=6 if b else 2)
RED = (220, 38, 38)
YELLOW, PINK, GRAY_L, LAVENDER, MINT = (255, 246, 204), (253, 226, 230), (238, 238, 238), (234, 228, 247), (225, 243, 236)
DARK, GRAY = (34, 34, 34), (110, 110, 110)
W = 1080
BRAND = "거여동 재활전문필라테스 · 챌린지필라테스"


def page_no(d, n, total=8):
    d.text((W - 40, 40), f"{n}/{total}", font=fk(26, False), fill=GRAY, anchor="ra")


def cover(out, photo):
    im = Image.open(photo).convert("RGB")
    s = min(im.size); im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2)).resize((W, W))
    ov = Image.new("RGBA", (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rectangle([0, 620, W, W], fill=(255, 255, 255, 235))
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"); d = ImageDraw.Draw(im)
    d.rounded_rectangle([60, 660, 330, 712], radius=26, fill=LAVENDER)
    d.text((195, 686), "어깨 통증 정보", font=fk(28), fill=DARK, anchor="mm")
    d.text((60, 740), "팔이 안 올라간다면?", font=fk(64), fill=DARK)
    d.text((60, 830), "회전근개 파열 증상과 자가진단", font=fk(52), fill=RED)
    d.text((60, 1000), BRAND, font=fk(26, False), fill=GRAY)
    im.save(os.path.join(out, "01_표지.jpg"), quality=93)


def anatomy(out, src):
    """이름표 붙은 해부도(1774x1157, 위 150px 머리글)를 앞/뒤 두 장으로 나눈다."""
    im = Image.open(src).convert("RGB")
    top, ph = 150, 887
    for k, (x0, title, sub, name) in enumerate([(0, "앞에서 본 어깨", "어깨뼈 앞면의 견갑하근", "02_해부도_앞.jpg"),
                                               (887, "뒤에서 본 어깨", "극상근 · 극하근 · 소원근", "03_해부도_뒤.jpg")]):
        panel = im.crop((x0, top, x0 + 887, top + ph)).resize((860, 860), Image.LANCZOS)
        c = Image.new("RGB", (W, W), "white"); d = ImageDraw.Draw(c)
        c.paste(panel, ((W - 860) // 2, 175))
        d.text((W // 2, 70), title, font=fk(52), fill=DARK, anchor="mm")
        d.text((W // 2, 132), sub, font=fk(32, False), fill=GRAY, anchor="mm")
        page_no(d, 2 + k)
        c.save(os.path.join(out, name), quality=93)


def reuse(out, cards):
    for n, (f, name) in enumerate([("card1.jpg", "04_4개근육.jpg"), ("card2.jpg", "05_손상vs오십견.jpg")]):
        c = Image.open(os.path.join(cards, f)).convert("RGB"); d = ImageDraw.Draw(c); page_no(d, 4 + n); c.save(os.path.join(out, name), quality=93)
    c = Image.open(os.path.join(cards, "card3.jpg")).convert("RGB"); d = ImageDraw.Draw(c); page_no(d, 7); c.save(os.path.join(out, "07_병원먼저.jpg"), quality=93)


def selftest(out):
    c = Image.new("RGB", (W, W), "white"); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, W, 18], fill=MINT)
    d.text((W // 2, 112), "집에서 해보는 자가진단", font=fk(58), fill=DARK, anchor="mm")
    d.text((W // 2, 182), "어깨가 불편할 때 이렇게 확인해 보세요", font=fk(32, False), fill=GRAY, anchor="mm")
    steps = [(MINT, "①", ["팔을 옆으로 어깨 높이까지 들었다가", "천천히 내려 보세요"], "중간에 힘없이 툭 떨어진다면 의심"),
             (LAVENDER, "②", ["등 뒤로 손을 돌려", "반대쪽 날개뼈를 만져 보세요"], "좌우 차이가 크거나 아프면 확인 필요")]
    y = 250
    for bg, num, lines, res in steps:
        d.rounded_rectangle([90, y, W - 90, y + 270], radius=30, fill=bg)
        d.ellipse([125, y + 40, 205, y + 120], fill="white")
        d.text((165, y + 80), num, font=fk(44), fill=DARK, anchor="mm")
        yy = y + 45
        for ln in lines:
            d.text((240, yy), ln, font=fk(38), fill=DARK); yy += 56
        d.text((240, yy + 22), res, font=fk(32), fill=RED)
        y += 300
    d.text((W // 2, 905), "※ 자가진단은 참고용이에요. 정확한 진단은 병원 검사(초음파, MRI)로!", font=fk(28, False), fill=GRAY, anchor="mm")
    d.text((W // 2, W - 50), BRAND, font=fk(26, False), fill=GRAY, anchor="mm")
    page_no(d, 6)
    c.save(os.path.join(out, "06_자가진단.jpg"), quality=93)


def outro(out):
    c = Image.new("RGB", (W, W), "white"); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, W, 18], fill=PINK)
    d.text((W // 2, 120), "어깨 재활, 순서가 중요해요", font=fk(56), fill=DARK, anchor="mm")
    d.text((W // 2, 195), "힘을 키우기 전에 날개뼈와 등의 자세부터", font=fk(34, False), fill=GRAY, anchor="mm")
    rows = [(YELLOW, "100% 원장 1:1 직강", "모든 수업을 원장이 직접 진행해요"), (PINK, "20년 재활 지도 경력", "운동선수 출신 · 한국체육대학원 · 수중재활 임상"),
            (GRAY_L, "1:1 프라이빗 수업", "그날 컨디션에 맞춰 수업을 바꿔요"), (LAVENDER, "첫 수업 무료 체험", "충분히 받아보시고 결정하세요")]
    y = 260
    for bg, a, b in rows:
        d.rounded_rectangle([90, y, W - 90, y + 135], radius=26, fill=bg)
        d.text((130, y + 30), a, font=fk(38), fill=DARK)
        d.text((130, y + 82), b, font=fk(28, False), fill=GRAY)
        y += 155
    d.text((W // 2, 900), "서울 송파구 위례서로 244, 풍산리치안 4층 411호", font=fk(30, False), fill=DARK, anchor="mm")
    d.text((W // 2, 950), "예약·문의는 프로필 링크 또는 DM으로", font=fk(32), fill=RED, anchor="mm")
    d.text((W // 2, W - 50), BRAND, font=fk(26, False), fill=GRAY, anchor="mm")
    page_no(d, 8)
    c.save(os.path.join(out, "08_센터안내.jpg"), quality=93)


if __name__ == "__main__":
    out, photo, anat, cards = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    cover(out, photo); anatomy(out, anat); reuse(out, cards); selftest(out); outro(out)
    print("saved", out)

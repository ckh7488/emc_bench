"""Draw the single-page fabrication brief for the standard or BMS quote."""
import argparse
import io
import os
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
STANDARD = ROOT / "hw/bench_r5/quote/RFQ_supplier.pdf"
BMS = ROOT / "output/pdf/BMS_테스트_보드_제작사양.pdf"
WIDTH, HEIGHT = A4
L, R = 37, WIDTH - 37
INK, TEXT, SUB = "#102E3B", "#203E49", "#405F6C"
TEAL, EDGE, TAB = "#006E62", "#C7D6DA", "#BD520D"


def fonts():
    folder = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts"
    variable = folder / "NotoSansKR-VariableFont_wght.ttf"
    if variable.is_file():
        from fontTools import subset
        from fontTools.ttLib import TTFont as Variable
        from fontTools.varLib.instancer import instantiateVariableFont
        face = Variable(variable, recalcTimestamp=False)
        glyphs = subset.Subsetter()
        glyphs.populate(text=Path(__file__).read_text(encoding="utf8"))
        glyphs.subset(face)
        for key, weight in (("Regular", 450), ("Bold", 700)):
            stream = io.BytesIO()
            fixed = instantiateVariableFont(face, {"wght": weight})
            fixed["name"].setName("NotoSansKR-" + key, 6, 3, 1, 0x409)
            fixed.save(stream)
            stream.seek(0)
            pdfmetrics.registerFont(TTFont(key, stream))
    else:
        for key, path in (("Regular", "malgun.ttf"), ("Bold", "malgunbd.ttf")):
            pdfmetrics.registerFont(TTFont(key, path))


def draw(path, project):
    c = Canvas(str(path), pagesize=A4, invariant=1, pageCompression=1)
    c.setTitle(project + " 제작 사양")
    c.setAuthor(project)
    c.setSubject("시제품 1세트 견적용")

    def label(x, y, s, size=11, bold=False, color=TEXT, align="left", limit=None):
        face = "Bold" if bold else "Regular"
        w = pdfmetrics.stringWidth(s, face, size)
        if limit and w > limit:
            raise ValueError((s, w, limit))
        x -= w * {"left": 0, "mid": 0.5, "right": 1}[align]
        c.setFillColor(HexColor(color))
        c.setFont(face, size)
        c.drawString(x, HEIGHT - y, s)

    def rule(y, start=L, end=R, color=EDGE, width=0.6):
        c.setLineWidth(width)
        c.setStrokeColor(HexColor(color))
        c.line(start, HEIGHT-y, end, HEIGHT-y)

    def box(x, y, w, h, fill, border=None):
        c.setFillColor(HexColor(fill))
        if border:
            c.setLineWidth(0.85)
            c.setStrokeColor(HexColor(border))
        c.rect(x, HEIGHT-y-h, w, h, fill=1, stroke=bool(border))

    label(L, 55, project + " 제작 사양", 23, True, INK)
    label(R, 53, "시제품 1세트  /  견적용", 11, True, TEAL, "right")
    label(L, 80, "FR-4     ·     공칭 두께 1.6 mm     ·     외층 동박 35 µm     ·     상면 부분 실장", 11, False, SUB)

    # Quantities are per supplied file, including both halves of each panel.
    table = [
        ("구분", "제작", "크기 (mm)", "층수", "SMT", "납품"),
        ("01", "단품 1장", "206 × 188", "2층", "69곳", "1장"),
        ("02", "이종 합판 1장", "236 × 213", "4층", "82곳", "2장"),
        ("05", "동일 합판 1장", "78 × 38", "2층", "24곳", "2장"),
        ("합계", "3장", "", "", "175곳", "5장"),
    ]
    centers = [68, 157, 269, 357, 437, 521]
    for i, row in enumerate(table):
        y = 99 + i*30
        if i == 0:
            box(L, y, R-L, 30, INK)
        elif i == 4:
            box(L, y, R-L, 30, "#E7F4F1")
        else:
            rule(y+30)
        for j, value in enumerate(row):
            color = "#FFFFFF" if not i else TEAL if i == 4 else INK
            label(centers[j], y+19.8, value, 10.5 if not i else 11.5,
                  i in (0,4) or j == 0, color, "mid")

    label(L, 288, "02 · 05 합판 분리", 15, True, INK)
    label(R, 287, "부품면 기준   /   치수 mm   /   개략도", 9.5, False, SUB, "right")
    label(L, 314, "SMT 후 기판을 지지한 채 주황색 탭을 라우터로 제거해 주세요. 손으로 꺾지 마세요.", 11, False, TEXT, limit=R-L)
    rule(330)

    def panel(mid, number, parts, tabs, note):
        label(mid, 354, number + "번    중앙 홈 2 mm   ·   탭 " + str(len(tabs)) + "곳",
              11, True, INK, "mid")
        # The gap and webs are enlarged to identify what the router removes.
        top, h, gap = 370, 100, 10
        pos = mid - (sum(p[0] for p in parts)+gap) / 2
        for j, (width, name, dims) in enumerate(parts):
            box(pos, top, width, h, "#F0F8F6", TEAL)
            label(pos+width/2, top+46, name, 14, True, TEAL, "mid")
            label(pos+width/2, top+67, dims, 11, True, INK, "mid")
            if j == 0:
                for f in tabs:
                    box(pos+width-0.3, top+h*f-2.1, gap+0.6, 4.2, TAB)
            pos += width+gap
        label(mid, 492, note, 10, False, SUB, "mid", 252)

    panel(164, "02", [(91, "2P", "108 × 213"), (106, "4P", "126 × 213")],
          [n/213 for n in (20,60,106.5,153,193)], "좌표에 2P의 180° 회전 반영 · 추가 회전 금지")
    panel(431, "05", [(100, "05A", "38 × 38"), (100, "05B", "38 × 38")],
          [12.5/38,25.5/38], "절단선과 접지 동박 간격 0.35 mm")
    rule(510)
    label(L, 540, "제작 시 확인 사항", 15, True, INK)

    def item(y, title, *details):
        label(L, y, title, 11, True, TEAL)
        for n, line in enumerate(details):
            label(L+80, y+n*18, line, 10.6, False, TEXT, limit=R-L-80)

    item(564, "02번 4층", "내층 동박 15.2 µm · 프리프레그 상·하 각 0.2104 mm · 코어 절연층 1.065 mm",
         "첨부 거버 그대로 제작이 어려우면 변경 전에 가능한 적층표를 보내 주세요.")
    rule(593)
    item(611, "표면처리", "01·02번은 무연 HASL 기준입니다. 05번은 가능한 표면처리 방식을 알려 주세요.",
         "SMA 다리 사이 최소 간격 1.651 mm · 표면처리 후 기판 두께 범위 회신 요청")
    rule(640)
    item(658, "홀 가공", "01번   바나나 잭부 두께 1.60 mm 이상 · 더블 D 홀 4곳 · JP1·2 도금 후 Ø2.19~2.29 mm",
         "02번   SW1 장착 홀 기판당 9곳 · 도금 후 내경 Ø1.86 mm 이상")
    rule(687)
    item(705, "SMT", "01번   L1~L6 고정 패드 납땜 · T1·T2 몸체 표식은 6번 핀",
         "폴더별 SMT_BOM.csv와 SMT_POS.csv 기준 실장 · 첨부된 페이스트 거버만 사용",
         "좌측 상단 원점 · 오른쪽 +X · 위쪽 +Y · 반시계 회전 · 단위 mm")
    rule(752)
    item(770, "부품 구매", "구매 수량 = 엑셀 BOM의 ‘SMT’ + ‘별도 납품’  (CSV 수량 포함)",
         "별도 납품분은 품번별로 포장해 주세요. 부품 대체나 가공 변경은 사전 협의 바랍니다.")
    rule(804, color=TEAL, width=1.1)
    c.showPage()
    c.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bms", action="store_true", help="Generate the one-off BMS handout")
    args = parser.parse_args()
    fonts()
    draw(BMS if args.bms else STANDARD, "BMS 테스트 보드" if args.bms else "EMC R5")

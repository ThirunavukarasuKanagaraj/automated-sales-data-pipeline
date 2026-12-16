"""Regenerates docs/architecture.svg (no dependencies):  python docs/make_architecture_diagram.py"""
from pathlib import Path

F = "font-family='Segoe UI,Helvetica,Arial,sans-serif'"
out = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 800' width='1600' height='800' {F}>",
       "<defs>"
       "<marker id='a' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' markerHeight='8' orient='auto-start-reverse'>"
       "<path d='M0 0L10 5L0 10z' fill='#444'/></marker>"
       "<marker id='r' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' markerHeight='8' orient='auto-start-reverse'>"
       "<path d='M0 0L10 5L0 10z' fill='#B53A3A'/></marker>"
       "<marker id='p' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' markerHeight='8' orient='auto-start-reverse'>"
       "<path d='M0 0L10 5L0 10z' fill='#7340B0'/></marker></defs>",
       "<rect width='1600' height='800' fill='#ffffff'/>",
       "<text x='800' y='52' text-anchor='middle' font-size='30' font-weight='700' fill='#1b1b1b'>"
       "Automated Sales Data Pipeline - Architecture</text>"]


def box(x, y, w, h, title, lines, fill, stroke):
    out.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='18' fill='{fill}' stroke='{stroke}' stroke-width='3'/>")
    ty = y + h / 2 - (len(lines) * 9) + (6 if lines else 6)
    out.append(f"<text x='{x + w / 2}' y='{ty - 4 if lines else y + h / 2 + 8}' text-anchor='middle' "
               f"font-size='22' font-weight='700' fill='#1b1b1b'>{title}</text>")
    for i, line in enumerate(lines):
        out.append(f"<text x='{x + w / 2}' y='{ty + 26 + i * 20}' text-anchor='middle' font-size='15' fill='#333'>{line}</text>")


def arrow(x1, y1, x2, y2, color="#444", marker="a"):
    out.append(f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{color}' stroke-width='3' marker-end='url(#{marker})'/>")


def label(x, y, text, color="#444"):
    out.append(f"<text x='{x}' y='{y}' text-anchor='middle' font-size='15' fill='{color}'>{text}</text>")


# sources
box(30, 250, 230, 120, "CSV files", ["data/raw/*.csv"], "#FFF1D6", "#C98A1B")
box(30, 440, 230, 120, "REST API", ["paginated + retries"], "#FFF1D6", "#C98A1B")
# stages
box(380, 330, 240, 170, "1. EXTRACT", ["extract.py", "chunked CSV / API pages"], "#DCEBFA", "#2F6DB5")
box(700, 330, 260, 170, "2. TRANSFORM", ["transform.py + validate.py", "clean - validate - dedup"], "#DCEBFA", "#2F6DB5")
box(1080, 330, 220, 170, "3. LOAD", ["load.py", "idempotent upsert"], "#DCEBFA", "#2F6DB5")
# database
box(1370, 140, 200, 520, "", [], "#E3F4E1", "#3E8E3A")
out.append("<text x='1470' y='190' text-anchor='middle' font-size='24' font-weight='700' fill='#1b1b1b'>MySQL</text>")
for name, y in [("sales", 250), ("etl_watermark", 350), ("etl_run_log", 450)]:
    out.append(f"<rect x='1395' y='{y}' width='150' height='60' rx='10' fill='#fff' stroke='#3E8E3A' stroke-width='2'/>")
    out.append(f"<text x='1470' y='{y + 37}' text-anchor='middle' font-size='17' fill='#222'>{name}</text>")
# rejects + reporting
box(700, 110, 260, 130, "Rejected rows", ["reports/rejects_*.csv", "(with reject_reason)"], "#FBE0E0", "#B53A3A")
box(1040, 600, 280, 130, "Analytical SQL", ["CTEs + window functions", "sql/analytics/*.sql"], "#EADCF8", "#7340B0")
box(680, 600, 280, 130, "Reports", ["reports/*.csv"], "#EADCF8", "#7340B0")

arrow(260, 310, 380, 395); arrow(260, 500, 380, 440)
arrow(620, 415, 700, 415); arrow(960, 415, 1080, 415); label(1020, 400, "clean rows")
arrow(1300, 415, 1395, 380)
arrow(830, 330, 830, 240, "#B53A3A", "r"); label(870, 292, "bad rows", "#B53A3A")
arrow(1420, 520, 1320, 640, "#7340B0", "p"); arrow(1040, 665, 960, 665, "#7340B0", "p")
out.append("<text x='800' y='775' text-anchor='middle' font-size='16' font-style='italic' fill='#444'>"
           "Watermark = 'loaded up to this date'  |  lookback window catches late rows  |  "
           "data + watermark commit in one transaction</text>")
out.append("</svg>")
Path(__file__).with_name("architecture.svg").write_text("\n".join(out) + "\n", encoding="utf-8")
#!/usr/bin/env python3
"""Make the picture side of one review item: render a PDF page to PNG and compute highlight boxes.

Run from the repo root with the converter's venv Python (it has pypdfium2 and pdfplumber), writing the PNGs to scratch outside the repo:
  ../ike-dex-docs/utilities/.venv/bin/python .claude/skills/review-board/scripts/review_item.py <pdf> <page 1-based> <out.png>
      [--scale 1.6] [--crop x0,y0,x1,y1 --crop-scale 7 --crop-out crop.png]
      [--box "text to find|n|kind"]...   (kind: bad, ok, note; matches a text LINE that contains the text)
      [--rect "x0,y0,x1,y1|n|kind"]...   (PDF points, origin top-left, for scans or when no text matches)

Prints one JSON object: page size, boxes in percent of the page (ready for the item's evidence.pdf.boxes).
Pass the PDF path as an argument; never run code from a PDF. Writes only the PNGs named.
"""
import argparse, json, sys
import pdfplumber, pypdfium2 as pdfium


def main():
    a = argparse.ArgumentParser()
    a.add_argument("pdf"); a.add_argument("page", type=int); a.add_argument("out")
    a.add_argument("--scale", type=float, default=1.6)
    a.add_argument("--crop"); a.add_argument("--crop-scale", type=float, default=7.0); a.add_argument("--crop-out")
    a.add_argument("--box", action="append", default=[]); a.add_argument("--rect", action="append", default=[])
    o = a.parse_args()
    doc = pdfium.PdfDocument(o.pdf)
    pg = doc[o.page - 1]
    pg.render(scale=o.scale).to_pil().convert("RGB").save(o.out, optimize=True)
    if o.crop:
        x0, y0, x1, y1 = [float(v) for v in o.crop.split(",")]
        s = o.crop_scale
        im = pg.render(scale=s).to_pil().convert("RGB").crop((int(x0 * s), int(y0 * s), int(x1 * s), int(y1 * s)))
        im.save(o.crop_out or o.out.replace(".png", "-crop.png"), optimize=True)
    plumb = pdfplumber.open(o.pdf).pages[o.page - 1]
    pw, ph = float(plumb.width), float(plumb.height)
    lines = plumb.extract_text_lines()
    boxes, missing = [], []

    def add(x0, y0, x1, y1, n, kind):
        b = {"x": round(x0 / pw * 100, 2), "y": round(y0 / ph * 100, 2), "w": round((x1 - x0) / pw * 100, 2),
             "h": round((y1 - y0) / ph * 100, 2), "kind": kind}
        if n:
            b["n"] = int(n) if str(n).isdigit() else n
        boxes.append(b)

    for spec in o.box:
        text, n, kind = (spec.split("|") + ["", "bad"])[:3]
        hit = [l for l in lines if text in l["text"]]
        if not hit:
            missing.append(text); continue
        for l in hit[:1]:
            add(l["x0"] - 2, l["top"] - 1, l["x1"] + 2, l["bottom"] + 1, n or None, kind or "bad")
    for spec in o.rect:
        r, n, kind = (spec.split("|") + ["", "bad"])[:3]
        x0, y0, x1, y1 = [float(v) for v in r.split(",")]
        add(x0, y0, x1, y1, n or None, kind or "bad")
    print(json.dumps({"page_points": [pw, ph], "image": o.out, "boxes": boxes, "text_not_found": missing}))


if __name__ == "__main__":
    sys.exit(main())

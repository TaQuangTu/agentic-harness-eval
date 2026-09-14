"""Render the assembled markdown report into the Word template.

Opens the template named by the content pack's brand.DOCX_TEMPLATE so its
theme, fonts, heading styles and footer are inherited, clears its body, and
writes the report content in the template's own table and heading formatting.

Runs after gen_report.py, which is what writes the markdown it reads.
"""
import os
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, RGBColor, Twips

import config

import brand

TEMPLATE = config.content_path(brand.DOCX_TEMPLATE)
SRC = config.out_path(brand.REPORT_BASENAME + ".md")
OUT = config.out_path(brand.REPORT_BASENAME + ".docx")

# Table rules, matching the --line token the deck theme uses.
BORDER = "D9DFE6"


def clear_body(doc):
    body = doc.element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)


def table_borders(table):
    tbl_pr = table._tbl.tblPr
    for tag in ("w:tblBorders", "w:tblStyle"):
        for el in tbl_pr.findall(qn(tag)):
            tbl_pr.remove(el)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), BORDER)
        borders.append(el)
    tbl_pr.append(borders)


#  Word's default is to divide the text width equally between the columns, which
#  is only ever right by accident. The maturity ladder has a column holding "L1"
#  and a column holding a 150-character sentence, and equal widths gave both of
#  them 2409 twips: the label column three-quarters empty, the explanation column
#  running to five lines. So each column is given a share of the width based on
#  how much text it actually carries.
#
#  The share is the square root of the longest cell, not the length itself. Length
#  alone is too greedy - one 300-character cell would take almost the whole table
#  and squeeze a 12-character heading to nothing - because a wide column wraps a
#  long cell onto fewer lines with diminishing returns, while a narrow column wraps
#  a short one catastrophically. The square root is the standard way to express
#  that: it grows, but sublinearly.
#
#  MIN_COL is a floor in twips (~0.4in) so no column is narrower than a couple of
#  short words, which is the case the whole rule exists to prevent.
TEXT_W = 9636      # the template's text column, in twips
MIN_COL = 620


def size_columns(table, header, body_rows, ncols):
    import math
    longest = [0] * ncols
    for row in ([header] if any(header) else []) + body_rows:
        for j, text in enumerate(row[:ncols]):
            #  Measure the rendered text: the markdown markers are not painted.
            plain = re.sub(r"[*`]", "", text)
            longest[j] = max(longest[j], len(plain))
    weights = [math.sqrt(max(n, 1)) for n in longest]
    total = sum(weights)
    widths = [max(MIN_COL, int(TEXT_W * w / total)) for w in weights]
    #  The floor can push the total over the text width, so take the overshoot
    #  back off the widest column - the only one with room to give it up.
    over = sum(widths) - TEXT_W
    if over > 0:
        widths[widths.index(max(widths))] -= over

    #  Word only honours these if the table is told not to autofit. Both the
    #  gridCol entries and every cell's own tcW have to agree, or Word silently
    #  recomputes the layout from the content and the widths are discarded.
    tbl_pr = table._tbl.tblPr
    for tag in ("w:tblLayout", "w:tblW"):
        for el in tbl_pr.findall(qn(tag)):
            tbl_pr.remove(el)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), str(sum(widths)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_w)
    table.autofit = False

    grid = table._tbl.find(qn("w:tblGrid"))
    for col, width in zip(grid.findall(qn("w:gridCol")), widths):
        col.set(qn("w:w"), str(width))
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = Twips(width)


INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")


def add_runs(par, text):
    """Handle **bold** and `code` inline spans."""
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("`") and part.endswith("`"):
            run = par.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(9)
        else:
            par.add_run(part)


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_sep(line):
    return bool(re.fullmatch(r"\|[\s\-:|]+\|", line.strip()))


def main():
    doc = Document(TEMPLATE)
    clear_body(doc)
    # styles.xml carries duplicate styleIds, which breaks lookup by name in
    # python-docx. Resolve the style objects once and assign them directly.
    by_name = {}
    for s in doc.styles:
        by_name.setdefault(s.name, s)

    lines = open(SRC, encoding="utf-8").read().splitlines()
    i = 0
    para_buf = []
    quote_buf = []

    def flush_para():
        if not para_buf:
            return
        par = doc.add_paragraph()
        add_runs(par, " ".join(para_buf))
        para_buf.clear()

    def flush_quote():
        if not quote_buf:
            return
        par = doc.add_paragraph()
        par.paragraph_format.left_indent = Pt(18)
        add_runs(par, " ".join(quote_buf))
        for run in par.runs:
            run.font.color.rgb = RGBColor(0x5A, 0x5A, 0x5A)
            run.font.size = Pt(9)
        quote_buf.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith(">"):
            flush_para()
            quote_buf.append(stripped.lstrip("> ").strip())
            i += 1
            continue
        flush_quote()

        if not stripped:
            flush_para()
            i += 1
            continue

        if stripped == "---":
            flush_para()
            doc.add_paragraph()
            i += 1
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            flush_para()
            level, text = len(m.group(1)), m.group(2)
            par = doc.add_paragraph(text)
            if text in brand.DOCX_TITLE_LINES:
                par.style = by_name["Title"]
                par.alignment = WD_ALIGN_PARAGRAPH.LEFT
            else:
                par.style = by_name["Heading %d" % level]
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and is_sep(lines[i + 1]):
            flush_para()
            header = split_row(stripped)
            i += 2
            body_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                body_rows.append(split_row(lines[i]))
                i += 1
            ncols = len(header)
            table = doc.add_table(rows=0, cols=ncols)
            table_borders(table)
            has_header = any(c for c in header)
            if has_header:
                cells = table.add_row().cells
                for c, text in zip(cells, header):
                    add_runs(c.paragraphs[0], text)
                    for run in c.paragraphs[0].runs:
                        run.bold = True
            for r in body_rows:
                cells = table.add_row().cells
                for c, text in zip(cells, r[:ncols]):
                    add_runs(c.paragraphs[0], text)
            size_columns(table, header, body_rows, ncols)
            doc.add_paragraph()
            continue

        para_buf.append(stripped)
        i += 1

    flush_para()
    flush_quote()
    doc.save(OUT)
    print("%s  %d paragraphs  %d tables" % (OUT, len(doc.paragraphs), len(doc.tables)))


if __name__ == "__main__":
    main()

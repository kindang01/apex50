"""
APEX-50 Commercial Finished-Product Builder (ZERO external pip dependencies!):
  Generates REAL, READY-TO-USE end-user retail files that buyers actually pay $29-$49 for:
    1. Native Microsoft Excel / Google Sheets `.xlsx` workbooks with LIVE FORMULAS (`=SUM`, `=IF`, `=LEN`),
       multi-sheet tabs, colored headers, blue input cells, currency/percent formats, and column widths.
    2. Native Microsoft Word / Google Docs `.docx` documents with styled title banners, headings,
       clean bordered tables, shaded callout boxes, and yellow-highlighted `[FILL-IN]` placeholders.
    3. Print-quality multi-page `.pdf` visual playbooks rendered via local Chrome/Edge Headless.
    4. High-converting `1280x720` Gumroad Cover & Product Gallery Preview `.png` images rendered via Chrome Headless.
"""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path
from typing import Any

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


def _find_browser() -> Path:
    for p in CHROME_CANDIDATES:
        if p.is_file():
            return p
    raise FileNotFoundError("Chrome/Edge not found for PDF/PNG rendering.")


def _xml_esc(s: Any) -> str:
    return (
        str(s if s is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


# ==============================================================================
# 1. REAL MICROSOFT EXCEL (.xlsx) BUILDER WITH LIVE FORMULAS & STYLING
# ==============================================================================
# Style indices in xl/styles.xml:
#   0: Default text
#   1: Brand Banner Title (Bold 14pt white on dark slate #1E293B)
#   2: Table Header (Bold 10pt white on accent #0F172A, thin border)
#   3: Input Cell — Editable (Light blue #E0F2FE fill, navy #0369A1 bold text, thin border)
#   4: Input Currency ($#,##0.00 on light blue #E0F2FE)
#   5: Input Percent (0.0% on light blue #E0F2FE)
#   6: Formula / Output Text (Soft green #ECFDF5 fill, bold #065F46 text, thin border)
#   7: Formula Currency ($#,##0.00, soft green #ECFDF5, bold #065F46)
#   8: Formula Percent (0.0%, soft green #ECFDF5, bold #065F46)
#   9: Standard Data Text (white fill, thin border)
#  10: Standard Currency ($#,##0.00, thin border)
#  11: Warning / Highlight Note (Soft amber #FEF3C7 fill, #92400E bold text, thin border)
#  12: Total Row Currency (Bold $#,##0.00, light gray #F1F5F9, top+bottom border)
#  13: Total Row Label (Bold text, light gray #F1F5F9)


def _col_letter(idx_1based: int) -> str:
    res = ""
    n = idx_1based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def _build_xlsx_styles(accent_hex: str = "0F766E") -> str:
    acc = accent_hex.lstrip("#").upper()
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="2">
    <numFmt numFmtId="164" formatCode="$#,##0.00;($#,##0.00);&quot;-&quot;"/>
    <numFmt numFmtId="165" formatCode="0.0%"/>
  </numFmts>
  <fonts count="7">
    <font><sz val="10"/><color rgb="FF0F172A"/><name val="Calibri"/></font>
    <font><b/><sz val="14"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF0369A1"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF065F46"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF92400E"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF0F172A"/><name val="Calibri"/></font>
  </fonts>
  <fills count="7">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1E293B"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF{acc}"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFE0F2FE"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFECFDF5"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFEF3C7"/></patternFill></fill>
  </fills>
  <borders count="3">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color rgb="FFCBD5E1"/></left>
      <right style="thin"><color rgb="FFCBD5E1"/></right>
      <top style="thin"><color rgb="FFCBD5E1"/></top>
      <bottom style="thin"><color rgb="FFCBD5E1"/></bottom>
      <diagonal/>
    </border>
    <border>
      <left style="thin"><color rgb="FF94A3B8"/></left>
      <right style="thin"><color rgb="FF94A3B8"/></right>
      <top style="medium"><color rgb="FF0F172A"/></top>
      <bottom style="double"><color rgb="FF0F172A"/></bottom>
      <diagonal/>
    </border>
  </borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="14">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="3" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="164" fontId="3" fillId="4" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="165" fontId="3" fillId="4" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="0" fontId="4" fillId="5" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="164" fontId="4" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="165" fontId="4" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment wrapText="1"/></xf>
    <xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="0" fontId="5" fillId="6" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment wrapText="1"/></xf>
    <xf numFmtId="164" fontId="6" fillId="5" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="0" fontId="6" fillId="5" borderId="2" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
  </cellXfs>
</styleSheet>"""


def build_xlsx(out_path: Path, sheets: list[dict[str, Any]], accent_hex: str = "0F766E") -> Path:
    """
    Create a genuine multi-sheet Microsoft Excel (.xlsx) workbook with live formulas & styling.
    Each sheet dict:
      {
        "name": "Sheet Name (<=31 chars)",
        "col_widths": [28, 14, ...],
        "freeze_row": 3,   # optional
        "rows": [
          [ (value_or_formula, style_idx), ... ],   # formula starts with '='
        ]
      }
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        sheet_overrides = "".join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        zf.writestr(
            "[Content_Types].xml",
            f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
  {sheet_overrides}
</Types>""",
        )
        zf.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>""",
        )
        wb_sheets = "".join(
            f'<sheet name="{_xml_esc(s["name"][:31])}" sheetId="{i}" r:id="rId{i}"/>'
            for i, s in enumerate(sheets, 1)
        )
        wb_rels = "".join(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        zf.writestr(
            "xl/workbook.xml",
            f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>{wb_sheets}</sheets>
</workbook>""",
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  {wb_rels}
  <Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>""",
        )
        zf.writestr("xl/styles.xml", _build_xlsx_styles(accent_hex))

        for s_idx, sheet in enumerate(sheets, 1):
            cols_xml = ""
            widths = sheet.get("col_widths") or []
            if widths:
                c_parts = [f'<col min="{c}" max="{c}" width="{w}" customWidth="1"/>' for c, w in enumerate(widths, 1)]
                cols_xml = f"<cols>{''.join(c_parts)}</cols>"
            freeze = int(sheet.get("freeze_row") or 0)
            views_xml = (
                f'<sheetViews><sheetView tabSelected="{1 if s_idx==1 else 0}" workbookViewId="0">'
                + (f'<pane ySplit="{freeze}" topLeftCell="A{freeze+1}" activePane="bottomLeft" state="frozen"/>' if freeze > 0 else "")
                + "</sheetView></sheetViews>"
            )
            row_xmls = []
            for r_num, row in enumerate(sheet["rows"], 1):
                ht = ' ht="28" customHeight="1"' if r_num == 1 else (' ht="24" customHeight="1"' if r_num == freeze else "")
                cells = []
                for c_num, cell in enumerate(row, 1):
                    val, style = cell if isinstance(cell, tuple) else (cell, 9)
                    ref = f"{_col_letter(c_num)}{r_num}"
                    if val is None or val == "":
                        cells.append(f'<c r="{ref}" s="{style}"/>')
                    elif isinstance(val, str) and val.startswith("="):
                        cells.append(f'<c r="{ref}" s="{style}"><f>{_xml_esc(val[1:])}</f></c>')
                    elif isinstance(val, (int, float)) and not isinstance(val, bool):
                        cells.append(f'<c r="{ref}" s="{style}"><v>{val}</v></c>')
                    else:
                        cells.append(f'<c r="{ref}" s="{style}" t="inlineStr"><is><t>{_xml_esc(val)}</t></is></c>')
                row_xmls.append(f'<row r="{r_num}"{ht}>{"".join(cells)}</row>')

            merges = sheet.get("merges") or []
            merge_xml = (
                f'<mergeCells count="{len(merges)}">' + "".join(f'<mergeCell ref="{m}"/>' for m in merges) + "</mergeCells>"
                if merges else ""
            )
            zf.writestr(
                f"xl/worksheets/sheet{s_idx}.xml",
                f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  {views_xml}
  {cols_xml}
  <sheetData>{"".join(row_xmls)}</sheetData>
  {merge_xml}
</worksheet>""",
            )
    return out_path


# ==============================================================================
# 2. REAL MICROSOFT WORD (.docx) BUILDER WITH TABLES, CALLOUTS & YELLOW BLANKS
# ==============================================================================


def _docx_runs_with_yellow_blanks(text: str, bold: bool = False, color: str = "1E293B", size_half_pt: int = 21) -> str:
    """Highlight `[FILL IN]` bracket placeholders in bright yellow so buyers immediately see what to customize!"""
    parts = re.split(r"(\[[^\]]+\])", str(text))
    out = []
    for p in parts:
        if not p:
            continue
        is_blank = p.startswith("[") and p.endswith("]")
        rpr = f'<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="{size_half_pt}"/>'
        if bold or is_blank:
            rpr += "<w:b/>"
        rpr += f'<w:color w:val="{"92400E" if is_blank else color}"/>'
        if is_blank:
            rpr += '<w:highlight w:val="yellow"/>'
        out.append(f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{_xml_esc(p)}</w:t></w:r>')
    return "".join(out)


def build_docx(out_path: Path, title: str, subtitle: str, blocks: list[dict[str, Any]], accent_hex: str = "0F766E") -> Path:
    """
    Create a genuine Microsoft Word (.docx) document ready for buyers to customize & send immediately.
    Supported block dicts:
      - {"type": "h1", "text": "..."}
      - {"type": "h2", "text": "..."}
      - {"type": "p", "text": "..."}  (any `[PLACEHOLDER]` auto-highlighted in yellow!)
      - {"type": "callout", "title": "...", "text": "..."}
      - {"type": "bullets", "items": ["...", ...]}
      - {"type": "table", "headers": [...], "rows": [[...], ...]}
      - {"type": "pagebreak"}
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    acc = accent_hex.lstrip("#").upper()
    body_parts: list[str] = []

    # Styled Cover Banner Box at Top
    body_parts.append(
        f'<w:p><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="1E293B"/><w:spacing w:before="0" w:after="60"/></w:pPr>'
        f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/><w:sz w:val="36"/><w:color w:val="FFFFFF"/></w:rPr>'
        f'<w:t xml:space="preserve">  {_xml_esc(title)}</w:t></w:r></w:p>'
    )
    body_parts.append(
        f'<w:p><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="{acc}"/><w:spacing w:before="0" w:after="240"/></w:pPr>'
        f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/><w:color w:val="FFFFFF"/></w:rPr>'
        f'<w:t xml:space="preserve">  {_xml_esc(subtitle)}  |  Yellow [BRACKETS] = Fill in your details &amp; send!</w:t></w:r></w:p>'
    )

    for b in blocks:
        bt = b.get("type", "p")
        if bt == "h1":
            body_parts.append(
                f'<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="12" w:space="4" w:color="{acc}"/></w:pBdr>'
                f'<w:spacing w:before="280" w:after="120"/></w:pPr>'
                f'{_docx_runs_with_yellow_blanks(b["text"], bold=True, color=acc, size_half_pt=28)}</w:p>'
            )
        elif bt == "h2":
            body_parts.append(
                f'<w:p><w:pPr><w:spacing w:before="200" w:after="80"/></w:pPr>'
                f'{_docx_runs_with_yellow_blanks(b["text"], bold=True, color="0F172A", size_half_pt=24)}</w:p>'
            )
        elif bt == "callout":
            body_parts.append(
                f'<w:p><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="F1F5F9"/>'
                f'<w:pBdr><w:left w:val="single" w:sz="24" w:space="8" w:color="{acc}"/></w:pBdr>'
                f'<w:spacing w:before="120" w:after="140"/></w:pPr>'
                f'{_docx_runs_with_yellow_blanks(b.get("title","") + ": ", bold=True, color=acc, size_half_pt=21)}'
                f'{_docx_runs_with_yellow_blanks(b.get("text",""), bold=False, color="1E293B", size_half_pt=21)}</w:p>'
            )
        elif bt == "bullets":
            for it in b.get("items") or []:
                body_parts.append(
                    f'<w:p><w:pPr><w:ind w:left="360"/><w:spacing w:before="40" w:after="60"/></w:pPr>'
                    f'{_docx_runs_with_yellow_blanks("•  " + str(it), bold=False, color="1E293B", size_half_pt=21)}</w:p>'
                )
        elif bt == "table":
            headers = b.get("headers") or []
            rows = b.get("rows") or []
            tbl_rows = []
            if headers:
                h_cells = "".join(
                    f'<w:tc><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{acc}"/></w:tcPr>'
                    f'<w:p><w:pPr><w:spacing w:before="60" w:after="60"/></w:pPr>'
                    f'{_docx_runs_with_yellow_blanks(h, bold=True, color="FFFFFF", size_half_pt=20)}</w:p></w:tc>'
                    for h in headers
                )
                tbl_rows.append(f"<w:tr>{h_cells}</w:tr>")
            for r in rows:
                d_cells = "".join(
                    f'<w:tc><w:p><w:pPr><w:spacing w:before="50" w:after="50"/></w:pPr>'
                    f'{_docx_runs_with_yellow_blanks(c, bold=False, color="1E293B", size_half_pt=20)}</w:p></w:tc>'
                    for c in r
                )
                tbl_rows.append(f"<w:tr>{d_cells}</w:tr>")
            body_parts.append(
                '<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/>'
                '<w:tblBorders><w:top w:val="single" w:sz="4" w:color="CBD5E1"/><w:bottom w:val="single" w:sz="4" w:color="CBD5E1"/>'
                '<w:left w:val="single" w:sz="4" w:color="CBD5E1"/><w:right w:val="single" w:sz="4" w:color="CBD5E1"/>'
                '<w:insideH w:val="single" w:sz="4" w:color="E2E8F0"/><w:insideV w:val="single" w:sz="4" w:color="E2E8F0"/></w:tblBorders>'
                f"</w:tblPr>{''.join(tbl_rows)}</w:tbl>"
                '<w:p><w:pPr><w:spacing w:before="0" w:after="100"/></w:pPr></w:p>'
            )
        elif bt == "pagebreak":
            body_parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        else:
            body_parts.append(
                f'<w:p><w:pPr><w:spacing w:before="40" w:after="100"/></w:pPr>'
                f'{_docx_runs_with_yellow_blanks(b.get("text",""), bold=bool(b.get("bold")), color="1E293B", size_half_pt=21)}</w:p>'
            )

    doc_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    {"".join(body_parts)}
    <w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080"/></w:sectPr>
  </w:body>
</w:document>"""

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>""",
        )
        zf.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>""",
        )
        zf.writestr("word/document.xml", doc_xml)
    return out_path


# ==============================================================================
# 3. CHROME HEADLESS MAGAZINE-QUALITY PDF & 1280x720 GUMROAD COVER PNG RENDERER
# ==============================================================================


def render_html_to_pdf(html_str: str, out_pdf: Path) -> Path:
    browser = _find_browser()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "book.html"
        src.write_text(html_str, encoding="utf-8")
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf.resolve()}",
            src.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if not out_pdf.is_file() or out_pdf.stat().st_size < 1000:
            raise RuntimeError(f"PDF render failed ({res.returncode}): {res.stderr[:240]}")
    return out_pdf


def render_html_to_png(html_str: str, out_png: Path, width: int = 1280, height: int = 720) -> Path:
    browser = _find_browser()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "card.html"
        src.write_text(html_str, encoding="utf-8")
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            f"--window-size={width},{height}",
            f"--screenshot={out_png.resolve()}",
            src.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if not out_png.is_file() or out_png.stat().st_size < 1000:
            raise RuntimeError(f"PNG render failed ({res.returncode}): {res.stderr[:240]}")
    return out_png

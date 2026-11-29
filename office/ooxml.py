# -*- coding: utf-8 -*-
"""
ooxml.py — كاتب ملفات Office (xlsx / docx) بدون أي مكتبات خارجية.
مكتبة بايثون القياسية فقط (zipfile + xml) => يعمل على أي جهاز وبدون إنترنت.
"""
from __future__ import annotations

import zipfile
from xml.sax.saxutils import escape

XML_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'

# ---------------------------------------------------------------- XLSX ------


def _col_letter(idx: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA"""
    out = ""
    idx += 1
    while idx:
        idx, rem = divmod(idx - 1, 26)
        out = chr(65 + rem) + out
    return out


def _sheet_xml(rows, widths=None, freeze_header=True) -> str:
    # ترتيب العناصر إلزامي في مخطط OOXML: sheetViews ثم cols ثم sheetData
    parts = [XML_HEAD, '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">']
    if freeze_header:
        parts.append('<sheetViews><sheetView workbookViewId="0">'
                     '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
                     '</sheetView></sheetViews>')
    if widths:
        parts.append("<cols>")
        for i, w in enumerate(widths):
            parts.append(f'<col min="{i+1}" max="{i+1}" width="{w}" customWidth="1"/>')
        parts.append("</cols>")
    parts.append("<sheetData>")
    for r, row in enumerate(rows, start=1):
        style = ' s="1"' if r == 1 else ""
        parts.append(f'<row r="{r}">')
        for c, value in enumerate(row):
            ref = f"{_col_letter(c)}{r}"
            if value is None or value == "":
                continue
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                parts.append(f'<c r="{ref}"{style}><v>{value}</v></c>')
            else:
                txt = escape(str(value))
                parts.append(f'<c r="{ref}"{style} t="inlineStr"><is><t xml:space="preserve">{txt}</t></is></c>')
        parts.append("</row>")
    parts.append("</sheetData>")
    parts.append("</worksheet>")
    return "".join(parts)


STYLES_XLSX = XML_HEAD + """<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="12"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>
<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1F3864"/><bgColor indexed="64"/></patternFill></fill></fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>
</styleSheet>"""


def write_xlsx(path: str, sheets: dict) -> str:
    """sheets: {اسم_الشيت: {"rows": [[...]], "widths": [..]}}"""
    names = list(sheets.keys())
    ct = [XML_HEAD, '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
          '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    for i in range(len(names)):
        ct.append(f'<Override PartName="/xl/worksheets/sheet{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
    ct.append("</Types>")

    wb = [XML_HEAD, '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" ',
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>']
    for i, n in enumerate(names):
        wb.append(f'<sheet name="{escape(n)}" sheetId="{i+1}" r:id="rId{i+1}"/>')
    wb.append("</sheets></workbook>")

    wb_rels = [XML_HEAD, '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i in range(len(names)):
        wb_rels.append(f'<Relationship Id="rId{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i+1}.xml"/>')
    wb_rels.append(f'<Relationship Id="rId{len(names)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>')
    wb_rels.append("</Relationships>")

    root_rels = (XML_HEAD +
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                 '</Relationships>')

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "".join(ct))
        z.writestr("_rels/.rels", root_rels)
        z.writestr("xl/workbook.xml", "".join(wb))
        z.writestr("xl/_rels/workbook.xml.rels", "".join(wb_rels))
        z.writestr("xl/styles.xml", STYLES_XLSX)
        for i, n in enumerate(names):
            spec = sheets[n]
            z.writestr(f"xl/worksheets/sheet{i+1}.xml",
                       _sheet_xml(spec.get("rows", []), spec.get("widths")))
    return path


# ---------------------------------------------------------------- DOCX ------


def _rpr(bold=False, size=22, color=None) -> str:
    """ترتيب عناصر rPr إلزامي في مخطط WordprocessingML:
    rFonts -> b -> color -> sz -> szCs -> rtl"""
    p = ["<w:rPr>", '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>']
    if bold:
        p.append("<w:b/>")
    if color:
        p.append(f'<w:color w:val="{color}"/>')
    p.append(f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>')
    p.append("<w:rtl/>")
    p.append("</w:rPr>")
    return "".join(p)


def _docx_paragraph(text: str, bold=False, size=22, color=None, align="right") -> str:
    jc = "right" if align == "right" else ("center" if align == "center" else "both")
    rpr = _rpr(bold, size, color)
    return (
        "<w:p><w:pPr>"
        f'<w:bidi/><w:jc w:val="{jc}"/>'
        + rpr +          # خصائص علامة الفقرة — تأتي بعد jc في المخطط
        "</w:pPr>"
        f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
    )


def _docx_table(rows) -> str:
    grid = []
    for r, row in enumerate(rows):
        cells = []
        for cell in row:
            run_props = (_rpr(True, 20, "FFFFFF") if r == 0 else _rpr(False, 20))
            shade = '<w:shd w:val="clear" w:fill="1F3864"/>' if r == 0 else ""
            cells.append(
                "<w:tc><w:tcPr>" + '<w:tcW w:w="2400" w:type="dxa"/>' + shade + "</w:tcPr>"
                f'<w:p><w:pPr><w:bidi/><w:jc w:val="right"/></w:pPr>'
                f'<w:r>{run_props}<w:t xml:space="preserve">{escape(str(cell))}</w:t></w:r></w:p></w:tc>'
            )
        grid.append("<w:tr>" + "".join(cells) + "</w:tr>")
    return (
        '<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:bidiVisual/><w:tblW w:w="0" w:type="auto"/>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="4" w:color="BFBFBF"/><w:left w:val="single" w:sz="4" w:color="BFBFBF"/>'
        '<w:bottom w:val="single" w:sz="4" w:color="BFBFBF"/><w:right w:val="single" w:sz="4" w:color="BFBFBF"/>'
        '<w:insideH w:val="single" w:sz="4" w:color="BFBFBF"/><w:insideV w:val="single" w:sz="4" w:color="BFBFBF"/>'
        '</w:tblBorders></w:tblPr>'
        '<w:tblGrid>' + '<w:gridCol w:w="2400"/>' * max(len(rows[0]) if rows else 1, 1) + '</w:tblGrid>'
        + "".join(grid) + "</w:tbl>"
    )


def write_docx(path: str, title: str, blocks) -> str:
    """blocks: قائمة من ("h1"|"h2"|"p"|"table", payload)"""
    ct = (XML_HEAD +
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
          '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
          '</Types>')
    root_rels = (XML_HEAD +
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                 '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                 '</Relationships>')
    doc_rels = (XML_HEAD +
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                '</Relationships>')
    core = (XML_HEAD +
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>' + escape(title) + '</dc:title>'
            '<dc:creator>نيو فيوتشر</dc:creator></cp:coreProperties>')
    styles = (XML_HEAD +
              '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              '<w:docDefaults><w:rPrDefault><w:rPr>'
              '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'
              '<w:sz w:val="22"/><w:szCs w:val="22"/><w:rtl/>'
              '</w:rPr></w:rPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:styleId="Normal" w:default="1"><w:name w:val="Normal"/></w:style>'
              '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/></w:style>'
              '</w:styles>')

    body = [_docx_paragraph(title, bold=True, size=32, color="1F3864", align="center")]
    for kind, payload in blocks:
        if kind == "h1":
            body.append(_docx_paragraph(payload, bold=True, size=26, color="1F3864"))
        elif kind == "h2":
            body.append(_docx_paragraph(payload, bold=True, size=23, color="2E5496"))
        elif kind == "p":
            body.append(_docx_paragraph(payload, align="both"))
        elif kind == "table":
            body.append(_docx_table(payload))
        elif kind == "pagebreak":
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    body.append('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/>'
                '</w:sectPr>')
    document = (XML_HEAD +
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body>' + "".join(body) + '</w:body></w:document>')

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("docProps/core.xml", core)
        z.writestr("word/_rels/document.xml.rels", doc_rels)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/document.xml", document)
    return path

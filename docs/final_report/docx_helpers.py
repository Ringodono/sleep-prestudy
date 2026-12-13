"""Formatting helpers that reproduce the course template's direct formatting (Calibri, navy/teal/orange)."""
import copy
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

NAVY, TEAL, ORANGE, GREY, DARK = "1F3A5F", "2A7F83", "E67E22", "6B7280", "1D1D1F"
BORDER, ZEBRA = "C8D4DF", "F4F7FA"


def _is_status(line, k):
    """A status cell starts with the status word followed by nothing or punctuation ("Pass (12/12)", "No"), so
    ordinary text such as "No report: ..." or "Metric ..." is not coloured."""
    return line.startswith(k) and (len(line) == len(k) or line[len(k):len(k) + 2] in (" (", ", ", "; ", " –", " -")
                                   or line[len(k)] in ",;:.)")


STATUS = {"Pass": "1B6E3A", "Yes": "1B6E3A", "Met": "1B6E3A", "Partly": "B26A00", "Fail": "A33333", "No": "A33333",
          "Not tested": "6B7280", "Not claimed": "6B7280", "Removed": "6B7280"}
W_FULL = 10200  # dxa, template table width


def _short(caption):
    """First clause of a caption (up to '. ', ': ' or '; ' outside brackets), for the List of Figures / Tables."""
    depth = 0
    for i, ch in enumerate(caption):
        depth += (ch == "(") - (ch == ")")
        if depth == 0 and ch in ".:;" and caption[i + 1:i + 2] == " " and caption[i - 1:i].isalnum() | (caption[i - 1:i] == ")"):
            return caption[:i]
    return caption.rstrip(".")


class Report:
    def __init__(self, template):
        self.doc = Document(template)
        body = self.doc.element.body
        for el in list(body):
            if el.tag != qn("w:sectPr"):
                body.remove(el)
        self.body = body
        self.refs, self.ref_order = {}, []
        self.fig_n = self.tab_n = self.eq_n = 0
        self.fig_order, self.tab_order = [], []
        self.caps = {"Figure": [], "Table": []}  # caption texts for the List of Figures / Tables
        self.cap_lists = []  # (placeholder paragraph, kind)

    def _style(self, style_id):
        return next(s for s in self.doc.styles if s.style_id == style_id)

    # ------------------------------------------------------------ text
    def _resolve(self, text):
        def cite(m):
            keys = [k.strip() for k in m.group(1).split(",")]
            nums = []
            for k in keys:
                if k not in self.refs_db:
                    raise KeyError(f"unknown reference {k}")
                if k not in self.ref_order:
                    self.ref_order.append(k)
                nums.append(self.ref_order.index(k) + 1)
            return "".join(f"[{n}]" for n in sorted(nums))
        text = re.sub(r"\{cite:([^}]+)\}", cite, text)
        text = re.sub(r"\{fig:(\w+)\}", lambda m: f"Figure {self.fig_keys.index(m.group(1)) + 1}", text)
        text = re.sub(r"\{tab:(\w+)\}", lambda m: f"Table {self.tab_keys.index(m.group(1)) + 1}", text)
        return text

    def _runs(self, p, text, size=11, color=DARK, bold=False, italic=False):
        """**bold** and _italic_ inline markup."""
        text = self._resolve(text)
        for part in re.split(r"(\*\*[^*]+\*\*|(?<![\w/.])_[^_]+_(?![\w/]|\.\w))", text):
            if not part:
                continue
            b, i = bold, italic
            if part.startswith("**") and part.endswith("**"):
                part, b = part[2:-2], True
            elif part.startswith("_") and part.endswith("_") and len(part) > 2:
                part, i = part[1:-1], True
            r = p.add_run(part)
            r.font.name, r.font.size, r.font.bold, r.font.italic = "Calibri", Pt(size), b, i
            r.font.color.rgb = RGBColor.from_string(color)
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        return p

    def p(self, text="", size=11, color=DARK, bold=False, italic=False, align=None, after=6, before=0, keep=False):
        para = self.doc.add_paragraph()
        pf = para.paragraph_format
        pf.space_after, pf.space_before, pf.line_spacing = Pt(after), Pt(before), 1.15
        if keep:
            pf.keep_with_next = True
        if align == "center":
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif align == "justify":
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        return self._runs(para, text, size, color, bold, italic)

    def bullets(self, items, size=11):
        for it in items:
            para = self.doc.add_paragraph()
            pf = para.paragraph_format
            pf.left_indent, pf.first_line_indent = Cm(0.6), Cm(-0.4)
            pf.space_after, pf.line_spacing = Pt(3), 1.15
            self._runs(para, "•  " + it, size)

    def h1(self, num, title, page_break=True):
        para = self.doc.add_paragraph(); para.style = self._style("Heading1")
        if page_break:
            para.paragraph_format.page_break_before = True
        para.paragraph_format.space_before, para.paragraph_format.space_after = Pt(6), Pt(8)
        for t, c in (((num + "  ") if num else "", ORANGE), (title, NAVY)):
            if t:
                r = para.add_run(t)
                r.font.name, r.font.size, r.font.bold = "Calibri", Pt(15), True
                r.font.color.rgb = RGBColor.from_string(c)

    def h2(self, title):
        para = self.doc.add_paragraph(); para.style = self._style("Heading2")
        pf = para.paragraph_format
        pf.space_before, pf.space_after, pf.keep_with_next = Pt(10), Pt(4), True
        r = para.add_run(title)
        r.font.name, r.font.size, r.font.bold = "Calibri", Pt(12), True
        r.font.color.rgb = RGBColor.from_string(TEAL)

    def h3(self, title):
        self.p(title, size=11, color=NAVY, bold=True, after=3, before=6, keep=True)

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ------------------------------------------------------------ tables
    def _cell(self, cell, text, width, header=False, fill=None, size=9.5, align=None):
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:type="dxa" w:w="{width}"/>'))
        if fill:
            tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:fill="{fill}"/>'))
        tcPr.append(parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:type="dxa" w:w="60"/><w:left w:type="dxa" w:w="100"/>'
                              f'<w:bottom w:type="dxa" w:w="60"/><w:right w:type="dxa" w:w="100"/></w:tcMar>'))
        if str(text).startswith("IMG:"):  # "IMG:<path>|<height cm>" puts a picture (e.g. a signature) in the cell
            path, h, maxw = str(text)[4:].rsplit("|", 2)
            from PIL import Image
            with Image.open(path) as im:
                ar = im.width / im.height
            h = min(float(h), float(maxw) / ar)
            para = cell.paragraphs[0]
            para.paragraph_format.space_after = Pt(0)
            para.add_run().add_picture(path, height=Cm(h))
            return
        lines = str(text).split("\n")
        para = cell.paragraphs[0]
        for k, line in enumerate(lines):
            if k:
                para = cell.add_paragraph()
            para.paragraph_format.space_after, para.paragraph_format.line_spacing = Pt(0), 1.05
            if align == "center":
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            colour = DARK
            if not header and len(line) < 40:  # short status cells ("Pass", "Partly (sign-off pending)") are coloured
                for k in sorted(STATUS, key=len, reverse=True):
                    if _is_status(line, k):
                        colour = STATUS[k]
                        break
            self._runs(para, line, size, "FFFFFF" if header else colour, bold=header or colour != DARK)

    def table(self, header, rows, widths, caption=None, key=None, size=10, first_col_bold=False):
        if caption:
            self.tab_n += 1
            self.tab_order.append(key)
            self._caption("Table", self.tab_n, caption, after=3, before=4, keep=True)
        scale = W_FULL / sum(widths)
        widths = [int(w * scale) for w in widths]
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        tblPr = t._tbl.tblPr
        tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:type="dxa" w:w="{W_FULL}"/>'))
        tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
        b = "".join(f'<w:{s} w:val="single" w:color="{BORDER}" w:sz="4"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        tblPr.append(parse_xml(f'<w:tblBorders {nsdecls("w")}>{b}</w:tblBorders>'))
        grid = t._tbl.tblGrid
        for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(w))
        hdr = t.rows[0]
        hdr._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        for c, txt, w in zip(hdr.cells, header, widths):
            self._cell(c, txt, w, header=True, fill=NAVY, size=size)
        for i, row in enumerate(rows):
            tr = t.rows[i + 1]
            tr._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
            for j, (c, txt, w) in enumerate(zip(tr.cells, row, widths)):
                self._cell(c, ("**" + txt + "**") if (first_col_bold and j == 0 and txt and "**" not in txt) else txt, w,
                           fill=ZEBRA if i % 2 else None, size=size)
        self.p("", after=4)
        return t

    def box(self, text, fill="EEF4F7", size=10.5):
        t = self.doc.add_table(rows=1, cols=1)
        tblPr = t._tbl.tblPr
        tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:type="dxa" w:w="{W_FULL}"/>'))
        tblPr.append(parse_xml(f'<w:tblBorders {nsdecls("w")}><w:left w:val="single" w:color="{NAVY}" w:sz="18"/></w:tblBorders>'))
        self._cell(t.rows[0].cells[0], text, W_FULL, fill=fill, size=size)
        self.p("", after=4)

    # ------------------------------------------------------------ captions and their lists
    def _caption(self, kind, n, caption, **kw):
        """'Table 3: <short title>' with a Word SEQ field for the number, so Word's / LibreOffice's list of figures and
        tables shows the short title with its page; the rest of the caption follows as a separate paragraph."""
        short = _short(caption)
        rest = caption[len(short):].lstrip(".:; ")
        kw1 = dict(kw)
        if rest:
            kw1.update(after=0, keep=True)
            short = short if short.endswith((".", ")")) else short + "."
        para = self.p("", size=9.5, color=GREY, italic=True, **kw1)
        self._runs(para, f"{kind} ", 9.5, GREY, italic=True)
        para._p.append(parse_xml(
            f'<w:fldSimple {nsdecls("w")} w:instr=" SEQ {kind} \\* ARABIC "><w:r><w:rPr><w:rFonts w:ascii="Calibri" '
            f'w:hAnsi="Calibri"/><w:i/><w:color w:val="{GREY}"/><w:sz w:val="19"/></w:rPr><w:t>{n}</w:t></w:r></w:fldSimple>'))
        self._runs(para, f": {short}", 9.5, GREY, italic=True)
        if rest:
            self.p(rest[0].upper() + rest[1:], size=9.5, color=GREY, italic=True, align=kw.get("align"),
                   after=kw.get("after", 6), keep=kw.get("keep", False))
        plain = re.sub(r"\*\*|(?<!\w)_|_(?!\w)", "", self._resolve(_short(caption)))
        self.caps[kind].append(plain.rstrip("."))

    def caption_list(self, kind):
        """Placeholder for the List of Figures / Tables; filled in save() once every caption is known."""
        para = self.doc.add_paragraph()
        self.cap_lists.append((para, kind))

    def _fill_field(self, para, instr, entries):
        """Replace placeholder paragraph `para` by a multi-paragraph field whose cached result is `entries`
        [(text, level)]; Word shows the entries as they are and adds page numbers when the field is updated."""
        anchor = para._p
        for i, (text, level) in enumerate(entries):
            q = self.p("", size=10, after=1)
            if level == 0:
                q.paragraph_format.space_before = Pt(3)
            elif level == 1:
                q.paragraph_format.left_indent = Cm(0.6)
            if i == 0:
                q._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:fldChar w:fldCharType="begin"/></w:r>'))
                q._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:instrText xml:space="preserve"> {instr} </w:instrText></w:r>'))
                q._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:fldChar w:fldCharType="separate"/></w:r>'))
            r = q.add_run(text)
            r.font.name, r.font.size, r.font.bold = "Calibri", Pt(10.5 if level == 0 else 10), level == 0
            if i == len(entries) - 1:
                q._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:fldChar w:fldCharType="end"/></w:r>'))
            anchor.addnext(q._p)
            anchor = q._p
        para._p.getparent().remove(para._p)

    def _fill_caption_lists(self):
        for para, kind in self.cap_lists:
            self._fill_field(para, f'TOC \\h \\z \\c "{kind}"',
                             [(f"{kind} {i}: {c}", 2) for i, c in enumerate(self.caps[kind], 1)])

    def _fill_toc(self):
        entries, after = [], False
        for el in self.body.iterchildren(qn("w:p")):
            if el is self.toc_para._p:
                after = True
                continue
            sty = el.find(qn("w:pPr") + "/" + qn("w:pStyle"))
            level = {"Heading1": 0, "Heading2": 1}.get(sty.get(qn("w:val")) if sty is not None else None)
            text = "".join(t.text or "" for t in el.iter(qn("w:t"))).strip()
            if after and level is not None and text:
                entries.append((text, level))
        self._fill_field(self.toc_para, 'TOC \\o "1-2" \\h \\z \\u', entries)

    # ------------------------------------------------------------ figures and equations
    def figure(self, path, caption, width_cm=17.0, key=None):
        self.fig_n += 1
        self.fig_order.append(key)
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.keep_with_next = True
        para.add_run().add_picture(str(path), width=Cm(width_cm))
        self._caption("Figure", self.fig_n, caption, align="center", after=8)

    def equation(self, omml):
        self.eq_n += 1
        xml = (f'<w:p {nsdecls("w", "m")}><w:pPr><w:tabs><w:tab w:val="center" w:pos="5100"/>'
               f'<w:tab w:val="right" w:pos="10200"/></w:tabs><w:spacing w:after="80"/></w:pPr>'
               f'<w:r><w:tab/></w:r><m:oMath>{omml}</m:oMath>'
               f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/></w:rPr><w:tab/><w:t>({self.eq_n})</w:t></w:r></w:p>')
        self.body.insert(len(self.body) - 1, parse_xml(xml))
        return self.eq_n

    def save(self, path):
        # the empty paragraph after the last table must stay (Word needs it) but must not spill onto a blank page
        last = [el for el in self.body if el.tag == qn("w:p")][-1]
        if not "".join(t.text or "" for t in last.iter(qn("w:t"))).strip():
            last.insert(0, parse_xml(f'<w:pPr {nsdecls("w")}><w:spacing w:before="0" w:after="0" w:line="20" '
                                     f'w:lineRule="exact"/><w:rPr><w:sz w:val="2"/></w:rPr></w:pPr>'))
        self._fill_caption_lists()
        if getattr(self, "toc_para", None) is not None:
            self._fill_toc()
        self.doc.save(path)

    def toc(self):
        """Table of contents field, pre-filled with the headings in save() so it is readable before Word updates it."""
        self.toc_para = self.doc.add_paragraph()
        settings = self.doc.settings.element
        settings.append(parse_xml(f'<w:updateFields {nsdecls("w")} w:val="true"/>'))


# ------------------------------------------------------------ OMML building blocks
def _r(t, plain=False):
    sty = '<m:rPr><m:nor/><m:sty m:val="p"/></m:rPr>' if plain else ""
    return f'<m:r>{sty}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr><m:t xml:space="preserve">{t}</m:t></m:r>'


def v(t):
    return _r(t)


def txt(t):
    return _r(t, plain=True)


def frac(n, d):
    return f"<m:f><m:num>{n}</m:num><m:den>{d}</m:den></m:f>"


def sub(b, s):
    return f"<m:sSub><m:e>{b}</m:e><m:sub>{s}</m:sub></m:sSub>"


def sqrt(x):
    return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{x}</m:e></m:rad>'


def paren(x):
    return f"<m:d><m:e>{x}</m:e></m:d>"


def nary(sym, under, body):
    return (f'<m:nary><m:naryPr><m:chr m:val="{sym}"/><m:supHide m:val="1"/></m:naryPr><m:sub>{under}</m:sub><m:sup/>'
            f'<m:e>{body}</m:e></m:nary>')


def cases(rows):
    inner = "".join(f"<m:e>{r}</m:e>" for r in rows)
    return f'<m:d><m:dPr><m:begChr m:val="{{"/><m:endChr m:val=""/></m:dPr><m:e><m:eqArr>{inner}</m:eqArr></m:e></m:d>'

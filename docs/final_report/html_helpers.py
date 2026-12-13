"""Web-page output of the final report: same API as docx_helpers.Report, MathML equations, figures as files."""
import html
import re
import shutil
from pathlib import Path

NAVY, TEAL, ORANGE, GREY = "1F3A5F", "2A7F83", "E67E22", "6B7280"


def _is_status(line, k):
    """A status cell starts with the status word followed by nothing or punctuation ("Pass (12/12)", "No"), so
    ordinary text such as "No report: ..." or "Metric ..." is not coloured."""
    return line.startswith(k) and (len(line) == len(k) or line[len(k):len(k) + 2] in (" (", ", ", "; ", " –", " -")
                                   or line[len(k)] in ",;:.)")


STATUS = {"Pass": "ok", "Yes": "ok", "Met": "ok", "Partly": "part", "Fail": "no", "No": "no", "Not tested": "muted",
          "Not claimed": "muted", "Removed": "muted"}

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0f1720);--ink:light-dark(#1d1d1f,#e8edf2);
--muted:light-dark(#5b6472,#9aa6b4);--navy:light-dark(#1f3a5f,#9cc3ee);--teal:light-dark(#22737a,#6fd0d3);
--orange:light-dark(#c4620f,#f0a15a);--line:light-dark(#c8d4df,#2c3a49);--zebra:light-dark(#f4f7fa,#141f2b);
--head:light-dark(#1f3a5f,#22406a);--box:light-dark(#eef4f7,#14222f);--ok:light-dark(#1b6e3a,#6fd39a);
--part:light-dark(#9a5a00,#f0b45a);--no:light-dark(#a33333,#ff8a8a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 "Source Sans 3",Calibri,"Segoe UI",sans-serif;overflow-x:clip}
main{max-width:1000px;margin:0 auto;padding:0 18px 80px}
header.cover{background:#1f3a5f;color:#fff;padding:44px 18px 36px}
header.cover>div{max-width:1000px;margin:0 auto}
header.cover .disc{font-weight:600;color:#9cc3ee;margin:0 0 10px;font-size:15px}
header.cover h1{font-size:44px;line-height:1.05;margin:0 0 8px;font-weight:700}
header.cover .sub{font-size:19px;color:#f0a15a;margin:0 0 6px;font-weight:600}
header.cover .proj{font-size:18px;margin:0;color:#dfe8f2}
nav.scroll{position:sticky;top:0;z-index:5;display:flex;gap:4px;overflow-x:auto;background:var(--bg);
border-bottom:1px solid var(--line);padding:8px 18px}
nav.scroll a{flex:none;color:var(--navy);text-decoration:none;font-size:14px;padding:6px 10px;border-radius:6px}
nav.scroll a:hover,nav.scroll a:focus-visible{background:var(--zebra);outline:2px solid var(--teal)}
@media(max-width:900px){nav.scroll{position:static}}
h2.h1{font-size:30px;line-height:1.15;color:var(--navy);margin:54px 0 14px;scroll-margin-top:64px}
h2.h1 .n{color:var(--orange);margin-right:10px}
h3.h2{font-size:20px;color:var(--teal);margin:30px 0 8px}
h4.h3{font-size:16.5px;color:var(--navy);margin:20px 0 4px}
p{margin:0 0 12px;max-width:72ch}p.just{max-width:none}
p.cap{font-size:14px;color:var(--muted);font-style:italic;margin:6px 0 4px}
p.small{font-size:14px;color:var(--muted)}
ul.caplist{list-style:none;padding:0;margin:0 0 12px;font-size:15px}ul.caplist li{margin:2px 0}
ul{margin:0 0 14px;padding-left:22px}li{margin:4px 0}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14.5px;margin:2px 0 18px}
th{background:var(--head);color:#fff;text-align:left;font-weight:600;padding:7px 9px;vertical-align:bottom}
td{border-bottom:1px solid var(--line);padding:7px 9px;vertical-align:top}
tbody tr:nth-child(even) td{background:var(--zebra)}
td.ok{color:var(--ok);font-weight:700}td.part{color:var(--part);font-weight:700}td.no{color:var(--no);font-weight:700}
td.muted{color:var(--muted);font-weight:700}
.box{background:var(--box);border-left:5px solid var(--navy);padding:14px 18px;margin:6px 0 20px}
.box p{margin:0 0 8px;max-width:none}.box p:last-child{margin:0}
figure{margin:18px 0 24px;text-align:center}
figure img{max-width:100%;height:auto;border:1px solid var(--line);background:#fff}
figcaption{font-size:14px;color:var(--muted);font-style:italic;margin-top:6px}
.eq{display:flex;align-items:center;gap:12px;margin:10px 0 14px;overflow-x:auto}
.eq math{flex:1;font-size:19px}.eq .no{color:var(--muted);flex:none}
ol.toc{columns:2;column-gap:40px;padding-left:0;list-style:none}ol.toc a{color:var(--navy)}
@media(max-width:700px){header.cover h1{font-size:34px}ol.toc{columns:1}table{font-size:13px}h2.h1{font-size:25px}}
"""


def _short(caption):
    """First clause of a caption (up to '. ', ': ' or '; ' outside brackets), for the List of Figures / Tables."""
    depth = 0
    for i, ch in enumerate(caption):
        depth += (ch == "(") - (ch == ")")
        if depth == 0 and ch in ".:;" and caption[i + 1:i + 2] == " " and caption[i - 1:i].isalnum() | (caption[i - 1:i] == ")"):
            return caption[:i]
    return caption.rstrip(".")


class Report:
    def __init__(self, template=None):
        self.parts, self.sections = [], []
        self.refs, self.ref_order = {}, []
        self.fig_n = self.tab_n = self.eq_n = 0
        self.fig_order, self.tab_order = [], []
        self.caps = {"Figure": [], "Table": []}
        self.files = {}
        self.cover = []

    # ------------------------------------------------------------ text
    def _resolve(self, text):
        def cite(m):
            nums = []
            for k in [k.strip() for k in m.group(1).split(",")]:
                if k not in self.refs_db:
                    raise KeyError(k)
                if k not in self.ref_order:
                    self.ref_order.append(k)
                nums.append(self.ref_order.index(k) + 1)
            return "".join(f"[{n}]" for n in sorted(nums))
        text = re.sub(r"\{cite:([^}]+)\}", cite, text)
        text = re.sub(r"\{fig:(\w+)\}", lambda m: f"Figure {self.fig_keys.index(m.group(1)) + 1}", text)
        return re.sub(r"\{tab:(\w+)\}", lambda m: f"Table {self.tab_keys.index(m.group(1)) + 1}", text)

    def _inline(self, text):
        out = []
        for part in re.split(r"(\*\*[^*]+\*\*|(?<![\w/.])_[^_]+_(?![\w/]|\.\w))", self._resolve(text)):
            if part.startswith("**") and part.endswith("**"):
                out.append(f"<strong>{html.escape(part[2:-2])}</strong>")
            elif part.startswith("_") and part.endswith("_") and len(part) > 2:
                out.append(f"<em>{html.escape(part[1:-1])}</em>")
            else:
                out.append(html.escape(part))
        return "".join(out)

    def p(self, text="", size=11, color=None, bold=False, italic=False, align=None, after=6, before=0, keep=False):
        if not text:
            return
        body = self._inline(text)
        if bold:
            body = f"<strong>{body}</strong>"
        if not self.sections:  # cover lines before the first section
            self.cover.append((text, size, color, bold, italic))
            return
        cls = "cap" if (italic and color == GREY) else ("just" if align == "justify" else "")
        self.parts.append(f'<p class="{cls}">{body}</p>' if cls else f"<p>{body}</p>")

    def bullets(self, items, size=11):
        self.parts.append("<ul>" + "".join(f"<li>{self._inline(i)}</li>" for i in items) + "</ul>")

    def h1(self, num, title, page_break=True):
        sid = f"s{len(self.sections) + 1}"
        self.sections.append((sid, num, title))
        n = f'<span class="n">{num}</span>' if num else ""
        self.parts.append(f'<h2 class="h1" id="{sid}">{n}{html.escape(title)}</h2>')

    def h2(self, title):
        self.parts.append(f'<h3 class="h2">{html.escape(title)}</h3>')

    def h3(self, title):
        self.parts.append(f'<h4 class="h3">{self._inline(title)}</h4>')

    def page_break(self):
        pass

    # ------------------------------------------------------------ tables, boxes, figures
    def _td(self, text):
        if str(text).startswith("IMG:"):  # picture in a cell (signature)
            path, h, _ = str(text)[4:].rsplit("|", 2)
            path = Path(path)
            rel = f"fig/{path.name}"
            self.files[rel] = path
            return f'<td><img src="{rel}" alt="signature" style="height:{float(h) * 1.6:.1f}em;max-width:100%"></td>'
        lines = str(text).split("\n")
        cls = ""
        if len(lines) == 1 and len(lines[0]) < 40:
            for k in sorted(STATUS, key=len, reverse=True):
                if _is_status(lines[0], k):
                    cls = STATUS[k]
                    break
        inner = "<br>".join(self._inline(x) for x in lines)
        return f'<td class="{cls}">{inner}</td>' if cls else f"<td>{inner}</td>"

    def table(self, header, rows, widths, caption=None, key=None, size=10, first_col_bold=False):
        if not self.sections:  # cover tables go to the top of the page
            self.cover.append(("TABLE", header, rows))
            return
        cap = ""
        if caption:
            self.tab_n += 1
            self.tab_order.append(key)
            self.caps["Table"].append(self._inline(_short(caption)))
            cap = f'<p class="cap" id="table-{self.tab_n}">Table {self.tab_n}: {self._inline(caption)}</p>'
        total = sum(widths)
        cols = "".join(f'<col style="width:{100 * w / total:.1f}%">' for w in widths)
        head = "".join(f"<th>{self._inline(h)}</th>" for h in header)
        body = ""
        for r in rows:
            cells = [("**" + c + "**") if (first_col_bold and j == 0 and c and "**" not in c) else c for j, c in enumerate(r)]
            body += "<tr>" + "".join(self._td(c) for c in cells) + "</tr>"
        wide = len(header) > 4
        tbl = f"<table><colgroup>{cols}</colgroup><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
        if wide:
            tbl = f'<div class="scroll">{tbl.replace("<table>", "<table style=\"min-width:720px\">")}</div>'
        self.parts.append(cap + tbl)

    def box(self, text, fill=None, size=10.5):
        if not self.sections:
            self.cover.append(("BOX", text))
            return
        self.parts.append('<div class="box">' + "".join(f"<p>{self._inline(x)}</p>" for x in str(text).split("\n")) + "</div>")

    def figure(self, path, caption, width_cm=17.0, key=None):
        self.fig_n += 1
        self.fig_order.append(key)
        path = Path(path)
        rel = f"fig/{path.name}"
        self.files[rel] = path
        pct = min(100, round(width_cm / 17.0 * 100))
        self.caps["Figure"].append(self._inline(_short(caption)))
        self.parts.append(f'<figure id="figure-{self.fig_n}"><img src="{rel}" alt="{html.escape(caption)}" style="width:{pct}%">'
                          f"<figcaption>Figure {self.fig_n}: {self._inline(caption)}</figcaption></figure>")

    def equation(self, mathml):
        self.eq_n += 1
        self.parts.append(f'<div class="eq"><math display="block"><mrow>{mathml}</mrow></math>'
                          f'<span class="no">({self.eq_n})</span></div>')
        return self.eq_n

    def toc(self):
        self.parts.append("@@TOC@@")

    def caption_list(self, kind):
        self.parts.append(f"@@LIST-{kind}@@")

    # ------------------------------------------------------------ page
    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        for rel, src in self.files.items():
            dst = path.parent / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        toc = '<ol class="toc">' + "".join(
            f'<li><a href="#{sid}">{html.escape((num + "  ") if num else "")}{html.escape(t)}</a></li>'
            for sid, num, t in self.sections) + "</ol>"
        nav = '<nav class="scroll" aria-label="Sections">' + "".join(
            f'<a href="#{sid}">{html.escape(num + " " + t if num else t)}</a>' for sid, num, t in self.sections) + "</nav>"
        lines = [c for c in self.cover if c[0] not in ("TABLE", "BOX")]
        tables = [c for c in self.cover if c[0] == "TABLE"]
        cover = (f'<header class="cover"><div><p class="disc">{html.escape(lines[0][0])}</p>'
                 f"<h1>{html.escape(lines[1][0])}</h1><p class=\"sub\">{html.escape(lines[2][0])}</p>"
                 f'<p class="proj">{html.escape(lines[3][0])}</p></div></header>')
        cover_tables = ""
        for _, header, rows in tables:
            head = "".join(f"<th>{html.escape(h)}</th>" for h in header)
            body = "".join("<tr>" + "".join(self._td(c) for c in r) + "</tr>" for r in rows)
            cover_tables += f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
        note = "".join(f'<p class="small">{self._inline(c[0])}</p>' for c in lines[4:])
        body = "\n".join(self.parts).replace("@@TOC@@", toc)
        for kind, caps in self.caps.items():
            items = "".join(f'<li><a href="#{kind.lower()}-{i}">{kind} {i}</a>: {c}</li>' for i, c in enumerate(caps, 1))
            body = body.replace(f"@@LIST-{kind}@@", f'<ul class="caplist">{items}</ul>')
        page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sleep Report Card final report</title>
<meta name="claude:search" content="Final technical report of an interdisciplinary design project: a software prototype that \
turns a sleep recording into nightly sleep metrics with ranges and trust labels, and its testing on public data. A long \
document with numbered sections, tables, equations and figures, laid out like a printed engineering report.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:ital,wght@0,400;0,600;0,700;1,400&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
{cover}
{nav}
<main>
<section aria-label="Project information" style="margin-top:28px">{cover_tables}{note}</section>
{body}
</main>
</body></html>
"""
        path.write_text(page, encoding="utf-8")


# ------------------------------------------------------------ MathML building blocks (same names as docx_helpers)
def v(t):
    return f"<mi>{html.escape(t)}</mi>"


def txt(t):
    return f"<mtext>{html.escape(t).replace(' ', '&#160;')}</mtext>"


def frac(n, d):
    return f"<mfrac><mrow>{n}</mrow><mrow>{d}</mrow></mfrac>"


def sub(b, s):
    return f"<msub><mrow>{b}</mrow><mrow>{s}</mrow></msub>"


def sqrt(x):
    return f"<msqrt><mrow>{x}</mrow></msqrt>"


def paren(x):
    return f"<mrow><mo>(</mo>{x}<mo>)</mo></mrow>"


def nary(sym, under, body):
    return f"<mrow><munder><mo>{sym}</mo><mrow>{under}</mrow></munder><mrow>{body}</mrow></mrow>"


def cases(rows):
    trs = "".join(f"<mtr><mtd>{r}</mtd></mtr>" for r in rows)
    return f'<mrow><mo>{{</mo><mtable columnalign="left">{trs}</mtable></mrow>'

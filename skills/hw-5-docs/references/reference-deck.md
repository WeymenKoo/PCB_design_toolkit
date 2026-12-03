<!-- Merged from the standalone skill "reference-deck" (2026-12-03). Unchanged method; read when the parent skill points here. -->

# Reference deck

These decks are **primary literature**: read alone, months later, by the user or a teammate, with no presenter. They must be dense enough to stand alone, traceable to sources, and physically clean (no clipped, overlapping or tiny text). Stage presentations are the user's own design work; don't use this skill for those unless asked.

The past decks were good in substance but broke physically: 110–155 words per median slide, text under 10 pt in ~280 places, stacked text boxes that collided, unreadable full-size LTspice screenshots, inconsistent title styles. The builder below makes those failures impossible or loud: every text box is measured with Arial metrics before placement; lists paginate; prose that doesn't fit is a build **error** telling you how many words to cut. Type never shrinks.

## Writing rules (what goes on a slide)

- **Title = the takeaway**, one line (~60 characters max at 24 pt). "Clearance is through air, creepage is along the surface", not "Clearance and creepage". The builder errors if a title wraps.
- **Every slide has an ID** by kind: `D` decision, `L` lecture/note (`L1.3`), `QR` quick-reference card, `F` figure, `T` test/result, `A` admin (checklist, open items). Cross-reference by ID ("see QR1"), never by slide number; the contents slide maps IDs to slides.
- **Every factual line carries a citation** `[n, p. x]` or `[n, Fig. y]`. The builder warns on citations with no reference entry and on references never cited.
- **References say how far they were read**: "Read in full", "Tables 4-1, 5-2 read", "Standard not read; via Altium reproduction". Future-you needs to know what to trust.
- **Uncertainty is tagged, not hidden**: `[ASSUME]` for an engineering assumption, `[VERIFY]` for a value not yet checked against the primary source. List both on an open-items slide.
- **Tie theory to the project**: concept slides get an "On this board:" box (relabel with `here_label`) and a "Rule of thumb:" box.
- **Decisions use one shape**: Decision (one sentence) → Why (bullets with cites) → Not chosen (each with the reason) → Read more (IDs) → Status → Evidence trail (files, sims, commits).
- **Measured numbers are not rounded**, and model-derived numbers say so ("macromodel estimate").
- **Split, don't shrink.** Reading density is fine (≤ ~200 words per slide); past that, make a continuation slide. One idea per slide.
- **Figures must be legible at slide size.** Crop screenshots to the region that matters; never paste a whole LTspice/KiCad window. Put directives and settings as text in a side panel (`figure` layout `side`), or as a `code` slide. Export plots at ≥150 dpi.
- Plain technical English, no hype words, no decorative bold. Keep the user's terms (net names, part refs, project IDs) exactly.

## Deck structures (pick one, adapt)

- **Reference / design record**: Cover → Contents → Part A Decisions (A0 rules on one page as a `table`, then D1..Dn, floor plan or block diagram as `figure`, pre-order `checklist`, open items `table`) → Part B Notes (L-slides, annotated literature) → Part C Quick reference (QR cards) → Appendix (glossary `table`, `references`, document control `table`).
- **Test / characterisation report**: Cover → Contents → Summary of findings (`panels`) → Setup (`figure` + side panel: equipment, settings) → one T-slide per test (method, result figure, pass/fail against requirement) → Derived requirements (`table`) → Open items → References.
- **Design review record**: Cover → What changed since last rev (`table`) → Findings by severity (`table`: ID, finding, evidence, action, owner) → Decisions taken (D-slides) → Actions (`checklist`) → References.

## Workflow

1. **Outline first.** Write the spec skeleton (sections + IDs + one-line titles) and show it to the user when the deck is more than ~15 slides; structure is cheap to change now and expensive later.
2. **Fill the spec** (JSON, format below). Keep the spec next to the .pptx as the source of truth: edits go into the spec and the deck is rebuilt, never hand-patched.
3. **Build**: `python3 refdeck.py deck.json deck.pptx`. Fix every `ERROR` by cutting words (the message says how many) or splitting the slide. Fix `WARN` citation mismatches.
4. **Render and look**: `python3 deckcheck.py deck.pptx render/`. It lints (off-slide, overlap, < 8 pt, word count) and writes contact sheets. **Open every contact sheet with the Read tool**, then render the densest slides at 80 dpi (`pdftoppm -r 80 -f N -l N`) and read those too. Measurement catches overflow inside a box; only the render catches renderer surprises (it found the 18 pt empty-paragraph bug). Never deliver an unrendered deck.
5. **Deliver** the .pptx and the rendered PDF, plus a short list of `[VERIFY]` / `[ASSUME]` items and anything you could not source.

Environment: needs `python-pptx`, Pillow, LibreOffice (`soffice`), `pdftoppm`, and Liberation fonts (metric-compatible with Arial / Courier New; `apt-get install fonts-liberation` if `fc-match Arial` doesn't return Liberation Sans). Only Arial and Courier New are measurable; don't switch fonts without re-validating fit.

## Spec format

```json
{"meta": {"project": "JY063 STIM Rev 1", "date": "2026-10-27", "rev": "B", "scope": "Bench verification only"},
 "slides": [ {"layout": "cover", ...}, {"layout": "contents"}, {"layout": "section", ...}, ... ]}
```
Text fields accept `**bold**` and `\n` line breaks. Optional on most layouts: `id`, `lead` (one-sentence intro under the title), `source` (grey italic line above the footer).

| layout | keys |
|---|---|
| `cover` | `title`, `subtitle`, `meta` {label: value} (purpose, primary source, status) |
| `contents` | none; built from sections and IDs |
| `section` | `title`, `crumb` (short name for the breadcrumb), `intro`, `items` [list] |
| `decision` | `id`, `title`, `decision`, `why` [..], `not_chosen` [..], `read_more`, `status`, `evidence`, `source` |
| `concept` | `id`, `title`, `kind` (crumb tag, e.g. "notes"), `lead`, `points` [..], `image`, `image_frac` (0.45), `caption`, `rule`, `here`, `here_label`, `source` |
| `panels` | `id`, `title`, `lead`, `panels` [{`head`, `items` [..], `bullet`}] (2–3 panels) |
| `figure` | `id`, `title`, `image`, `caption`, `side` [{`head`, `items`, `mono`}], `side_frac` (0.32), `source` |
| `table` | `id`, `title`, `lead`, `header` [..], `rows` [[..]], `widths` [ratios], `note`, `pt` (10.5), `source`; paginates as "(k of N)" |
| `checklist` | `id`, `title`, `rows` [[check, how, see]]; numbered automatically |
| `code` | `id`, `title`, `code` (string), `code_frac` (0.55), `header`+`rows` for an explainer table, `source` |
| `references` | `refs` [..] in citation order; paginates |

Geometry: 13.333 × 7.5 in, 0.6 in margins, title 24 pt bold, lead 13, body 12, tables 10.5, small/notes 10, sources 9, footer 8. Panels size to their content; nothing is stacked on anything else.

## refdeck.py

```python
#!/usr/bin/env python3
"""refdeck: build reading-first engineering reference decks (.pptx) from a JSON spec.

Every text box is measured with Arial-metric fonts before it is placed. Lists that
don't fit (tables, references, checklists) continue on a new slide; prose that doesn't
fit is a build ERROR naming the box and how many lines to cut. Type never shrinks.

usage: python3 refdeck.py spec.json out.pptx
"""
import json, os, re, sys, copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from PIL import ImageFont

# ---------- geometry (inches) and type scale (pt) ----------
W, H = 13.333, 7.5
ML, MR = 0.6, 0.6
CW = W - ML - MR                      # content width 12.133
TITLE_Y, TITLE_H = 0.32, 0.72
BODY_Y, BODY_B = 1.20, 6.55            # body zone top / bottom
SRC_Y, FOOT_Y = 6.62, 7.08
GAP = 0.25
PAD = 0.10                            # text inset L/R
PADV = 0.06
SZ = dict(title=24, lead=13, head=13, body=12, table=10.5, small=10, src=9, foot=8, mono=10.5)
LINE = 1.2                            # line height multiple used for measurement
GREY, INK = RGBColor(0x59, 0x59, 0x59), RGBColor(0x11, 0x11, 0x11)
PANEL, BANNER, HEADROW = RGBColor(0xF2, 0xF2, 0xF2), RGBColor(0xE8, 0xF0, 0xFB), RGBColor(0xEE, 0xEE, 0xEE)
FONT, MONO = "Arial", "Courier New"

_FD = "/usr/share/fonts/truetype/liberation/"
_FONTS = {}
def _font(pt, bold=False, mono=False):
    key = (pt, bold, mono)
    if key not in _FONTS:
        name = ("LiberationMono-" if mono else "LiberationSans-") + ("Bold" if bold else "Regular") + ".ttf"
        _FONTS[key] = ImageFont.truetype(_FD + name, size=int(round(pt * 20)))  # 20 px per pt
    return _FONTS[key]

def text_w(s, pt, bold=False, mono=False):
    return _font(pt, bold, mono).getlength(s) / 20 / 72 * 1.03   # inches, 3 % safety

def wrap(s, width_in, pt, bold=False, mono=False):
    """Greedy word wrap; returns list of lines. Long tokens are hard-split."""
    out = []
    for para in s.split("\n"):
        if mono:
            out += [para] if text_w(para, pt, mono=True) <= width_in else _hard(para, width_in, pt, mono=True)
            continue
        line = ""
        for wd in para.split(" "):
            t = (line + " " + wd) if line else wd
            if text_w(_plain(t), pt, bold) <= width_in:
                line = t
            else:
                if line:
                    out.append(line)
                line = wd if text_w(_plain(wd), pt, bold) <= width_in else ""
                if not line:
                    parts = _hard(wd, width_in, pt, bold)
                    out += parts[:-1]; line = parts[-1]
        out.append(line)
    return out

def _hard(s, w, pt, bold=False, mono=False):
    out, cur = [], ""
    for ch in s:
        if text_w(cur + ch, pt, bold, mono) > w and cur:
            out.append(cur); cur = ch
        else:
            cur += ch
    return out + [cur]

def _plain(s):
    return s.replace("**", "")

def block_h(items, width_in, pt, bullet=False, bold=False, mono=False, gap_pt=None):
    """Height in inches of a list of paragraphs."""
    gap_pt = (0 if mono else pt * 0.35) if gap_pt is None else gap_pt
    w = width_in - (0.22 if bullet else 0)
    n = sum(len(wrap(t, w, pt, bold, mono)) for t in items)
    return n * pt * LINE / 72 + max(0, len(items) - 1) * gap_pt / 72

class FitError(Exception):
    pass

# ---------- low-level shape helpers ----------
def _rich(p, text, pt, bold=False, mono=False, color=INK, italic=False):
    """Add runs to paragraph p; **x** marks bold. Empty text still gets a sized run
    (an empty paragraph otherwise renders at the 18 pt default and breaks the measured fit)."""
    if not text:
        text = " "
    for i, seg in enumerate(re.split(r"\*\*", text)):
        if not seg:
            continue
        r = p.add_run(); r.text = seg
        f = r.font; f.size = Pt(pt); f.name = MONO if mono else FONT
        f.bold = bold or (i % 2 == 1); f.italic = italic; f.color.rgb = color

def _bullet(p, on):
    pPr = p._p.get_or_add_pPr()
    if on:
        pPr.set("marL", str(Inches(0.22))); pPr.set("indent", str(-Inches(0.18)))
        bu = pPr.makeelement(qn("a:buChar"), {"char": "•"}); pPr.append(bu)
    else:
        pPr.append(pPr.makeelement(qn("a:buNone"), {}))

def textbox(slide, x, y, w, h, paras, pt, bullet=False, bold=False, mono=False, color=INK,
            fill=None, line=None, italic=False, name="text", align=None, anchor=MSO_ANCHOR.TOP, check=True):
    if isinstance(paras, str):
        paras = [paras]
    need = block_h(paras, w - 2 * PAD, pt, bullet, bold, mono) + 2 * PADV
    if check and need > h + 1e-6:
        import math
        lines_fit = int((h - 2 * PADV) * 72 / (pt * LINE))
        lines_need = sum(len(wrap(t, w - 2 * PAD - (0.22 if bullet else 0), pt, bold, mono)) for t in paras)
        words = sum(len(t.split()) for t in paras)
        keep = max(1, int(words * lines_fit / max(lines_need, 1)))
        raise FitError(f"'{name}' wraps to {lines_need} lines at {pt} pt but fits {lines_fit}: "
                       f"cut to ~{keep} words (now {words}) or split the slide.")
    sh = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    sh.name = name
    if fill is not None:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is not None:
        sh.line.color.rgb = line; sh.line.width = Pt(0.75)
    tf = sh.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(PAD); tf.margin_top = tf.margin_bottom = Inches(PADV)
    tf.vertical_anchor = anchor
    for i, t in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(0 if mono else pt * 0.35); p.line_spacing = 1.0
        if align:
            p.alignment = align
        _bullet(p, bullet)
        _rich(p, t, pt, bold, mono, color, italic)
    return need

def panel(slide, x, y, w, h, head, items, bullet=True, fill=PANEL, line=None, name="panel", pt=None, mono=False):
    """Heading + paragraphs inside one filled box (single shape: no stacked boxes)."""
    pt = pt or SZ["body"]
    paras = ([f"**{head}**"] if head else []) + list(items)
    hh = block_h([head], w - 2 * PAD, SZ["head"], bold=True) if head else 0
    need = hh + block_h(items, w - 2 * PAD, pt, bullet, mono=mono) + 2 * PADV + (pt * 0.35 / 72 if head else 0)
    if need > h + 1e-6:
        raise FitError(f"panel '{name}' ('{head}') needs {need:.2f} in, has {h:.2f} in. "
                       f"Cut ~{(need - h) * 72 / (pt * LINE):.0f} lines or split.")
    sh = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); sh.name = name
    if fill is not None:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is not None:
        sh.line.color.rgb = line; sh.line.width = Pt(0.75)
    tf = sh.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(PAD); tf.margin_top = tf.margin_bottom = Inches(PADV)
    for i, t in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt((SZ["head"] if (head and i == 0) else pt) * 0.35)
        is_head = head and i == 0
        _bullet(p, bullet and not is_head)
        _rich(p, t, SZ["head"] if is_head else pt, mono=mono and not is_head)
    return need

def panel_h(w, head, items, bullet=True, pt=None, mono=False):
    pt = pt or SZ["body"]
    hh = block_h([head], w - 2 * PAD, SZ["head"], bold=True) if head else 0
    return hh + block_h(items, w - 2 * PAD, pt, bullet, mono=mono) + 2 * PADV + (pt * 0.35 / 72 if head else 0)

# ---------- tables ----------
CELL_PL, CELL_PV = 0.06, 0.03
def _col_widths(rows, total, widths=None, pt=SZ["table"]):
    """Proportional widths, then raised so no column splits its longest word."""
    n = len(rows[0])
    if widths:
        s = sum(widths); cw = [total * w / s for w in widths]
    else:
        score = [max(min(len(_plain(str(r[c]))), 60) for r in rows) ** 0.8 + 2 for c in range(n)]
        s = sum(score); cw = [total * x / s for x in score]
    mins = [max(text_w(wd, pt, bold=(k == 0)) for k, r in enumerate(rows) for wd in _plain(str(r[c])).split() or [""])
            + 2 * CELL_PL + 0.02 for c in range(n)]
    for _ in range(n):
        short = [c for c in range(n) if cw[c] < mins[c]]
        if not short:
            break
        need = sum(mins[c] - cw[c] for c in short)
        donors = [c for c in range(n) if c not in short and cw[c] > mins[c]]
        spare = sum(cw[c] - mins[c] for c in donors)
        if spare <= 0:
            break
        for c in short:
            cw[c] = mins[c]
        for c in donors:
            cw[c] -= need * (cw[c] - mins[c]) / spare
    return cw

def row_h(row, cws, pt, bold=False):
    return max(len(wrap(_plain(str(c)), cw - 2 * CELL_PL, pt, bold)) for c, cw in zip(row, cws)) * pt * LINE / 72 + 2 * CELL_PV + 0.02

def add_table(slide, x, y, w, header, rows, pt, widths=None, name="table"):
    cws = _col_widths([header] + rows, w, widths, pt)
    hs = [row_h(header, cws, pt, True)] + [row_h(r, cws, pt) for r in rows]
    gs = slide.shapes.add_table(len(rows) + 1, len(header), Inches(x), Inches(y), Inches(w), Inches(sum(hs)))
    gs.name = name
    t = gs.table
    tblPr = t._tbl.tblPr
    for k in ("bandRow", "firstRow"):
        tblPr.set(k, "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is not None:
        sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # 'No Style, Table Grid'
    for c, cw in enumerate(cws):
        t.columns[c].width = Inches(cw)
    for r, (vals, rh) in enumerate(zip([header] + rows, hs)):
        t.rows[r].height = Inches(rh)
        for c, v in enumerate(vals):
            cell = t.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(CELL_PL)
            cell.margin_top = cell.margin_bottom = Inches(CELL_PV)
            cell.fill.solid(); cell.fill.fore_color.rgb = HEADROW if r == 0 else RGBColor(0xFF, 0xFF, 0xFF)
            tf = cell.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]; p.line_spacing = 1.0
            _rich(p, str(v), pt, bold=(r == 0))
    return sum(hs)

def split_rows(header, rows, w, pt, avail, widths=None):
    """Greedy pagination of table rows into chunks that fit avail inches."""
    cws = _col_widths([header] + rows, w, widths, pt)
    hh = row_h(header, cws, pt, True)
    chunks, cur, used = [], [], hh
    for r in rows:
        rh = row_h(r, cws, pt)
        if hh + rh > avail:
            raise FitError(f"a single table row is taller than the slide body: {str(r)[:60]}... shorten it")
        if used + rh > avail and cur:
            chunks.append(cur); cur, used = [], hh
        cur.append(r); used += rh
    chunks.append(cur)
    return chunks

# ---------- deck ----------
class Deck:
    def __init__(self, meta):
        self.meta = meta
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.blank = self.prs.slide_layouts[6]
        self.index = {}      # id -> slide number
        self.toc = []        # (section title, first slide, ids)
        self.cites = set()

    def new(self, title, crumb="", source=None):
        s = self.prs.slides.add_slide(self.blank)
        n = len(self.prs.slides)
        if title:
            textbox(s, ML, TITLE_Y, CW, TITLE_H, title, SZ["title"], bold=True, name="title",
                    anchor=MSO_ANCHOR.BOTTOM)
        if crumb:
            textbox(s, W / 2, 0.04, W / 2 - MR, 0.26, crumb, SZ["src"], color=GREY, name="crumb",
                    align=PP_ALIGN.RIGHT, check=False)
        if source:
            textbox(s, ML, SRC_Y, CW, 0.40, "Source: " + source, SZ["src"], color=GREY, italic=True, name="source")
        m = self.meta
        foot = "  |  ".join(x for x in [m.get("project"), m.get("date"), ("Rev " + m["rev"]) if m.get("rev") else None,
                                       m.get("scope")] if x)
        textbox(s, ML, FOOT_Y, CW - 1.0, 0.28, foot, SZ["foot"], color=GREY, name="footer", check=False)
        textbox(s, W - MR - 0.9, FOOT_Y, 0.9, 0.28, str(n), SZ["foot"], color=GREY, name="pageno",
                align=PP_ALIGN.RIGHT, check=False)
        return s, n

    def track(self, spec, n):
        if spec.get("id"):
            self.index[spec["id"]] = n
        self.cites |= set(int(c) for grp in re.findall(r"\[(\d+(?:\s*[,\-–]\s*\d+)*)\]", json.dumps(spec, ensure_ascii=False))
                          for c in re.findall(r"\d+", grp))

def _title(sp):
    return f"{sp['id']}  {sp['title']}" if sp.get("id") else sp.get("title", "")

def _body_top(d, s, lead):
    y = BODY_Y
    if lead:
        h = block_h([lead], CW - 2 * PAD, SZ["lead"]) + 2 * PADV
        textbox(s, ML, y, CW, h, lead, SZ["lead"], name="lead")
        y += h + 0.12
    return y

def _bottom(sp):
    return SRC_Y - 0.08 if sp.get("source") else BODY_B

# ---------- layouts ----------
def L_cover(d, sp, sec):
    s, n = d.new(None)
    textbox(s, ML, 2.0, CW, 1.2, sp["title"], 36, bold=True, name="cover-title", anchor=MSO_ANCHOR.BOTTOM)
    if sp.get("subtitle"):
        textbox(s, ML, 3.3, CW, 0.9, sp["subtitle"], 18, color=GREY, name="cover-sub")
    rows = [[k, v] for k, v in sp.get("meta", {}).items()]
    if rows:
        add_table(s, ML, 4.5, 7.5, ["Item", "Value"], rows, SZ["table"], widths=[1, 3])
    d.track(sp, n)

def L_section(d, sp, sec):
    s, n = d.new(None, crumb=sec)
    textbox(s, ML, 2.3, CW, 1.0, sp["title"], 32, bold=True, name="section-title", anchor=MSO_ANCHOR.BOTTOM)
    if sp.get("intro"):
        textbox(s, ML, 3.45, CW, 0.9, sp["intro"], SZ["lead"], color=GREY, name="section-intro")
    if sp.get("items"):
        textbox(s, ML, 4.4, CW, 2.1, sp["items"], SZ["body"], bullet=True, name="section-items")
    d.track(sp, n)

def L_decision(d, sp, sec):
    """Decision | Why (left) | Not chosen (right) | Read more."""
    s, n = d.new(_title(sp), crumb=f"{sec}  ·  decision", source=sp.get("source"))
    y = BODY_Y
    h = block_h(["Decision  " + sp["decision"]], CW - 2 * PAD, SZ["lead"]) + 2 * PADV + 0.04
    textbox(s, ML, y, CW, h, "**Decision**  " + sp["decision"], SZ["lead"], fill=BANNER, name="decision")
    y += h + GAP
    bottom = _bottom(sp)
    tail = []
    if sp.get("read_more"):
        tail.append("**Read more:** " + sp["read_more"])
    if sp.get("status"):
        tail.append("**Status:** " + sp["status"])
    if sp.get("evidence"):
        tail.append("**Evidence trail:** " + sp["evidence"])
    th = block_h(tail, CW - 2 * PAD, SZ["small"]) + 2 * PADV if tail else 0
    avail = bottom - y - (th + 0.1 if tail else 0)
    colw = (CW - GAP) * 0.58
    ph = min(avail, max(panel_h(colw, "Why", sp["why"]), panel_h(CW - colw - GAP, "Not chosen", sp.get("not_chosen", []))))
    if max(panel_h(colw, "Why", sp["why"]), panel_h(CW - colw - GAP, "Not chosen", sp.get("not_chosen", []))) > avail:
        ph = avail  # panel() raises with a precise message
    panel(s, ML, y, colw, ph, "Why", sp["why"], name="why")
    panel(s, ML + colw + GAP, y, CW - colw - GAP, ph, "Not chosen", sp.get("not_chosen", []),
          fill=None, line=RGBColor(0xBF, 0xBF, 0xBF), name="not-chosen")
    if tail:
        textbox(s, ML, y + ph + 0.15, CW, th, tail, SZ["small"], color=GREY, name="read-more")
    d.track(sp, n)

def L_concept(d, sp, sec):
    """Claim title; bullets (+ optional figure right); rule-of-thumb and applies-here boxes."""
    s, n = d.new(_title(sp), crumb=f"{sec}  ·  {sp.get('kind', 'notes')}", source=sp.get("source"))
    y = _body_top(d, s, sp.get("lead"))
    bottom = _bottom(sp)
    boxes = [(k, sp[k]) for k in ("rule", "here") if sp.get(k)]
    labels = {"rule": "Rule of thumb:", "here": sp.get("here_label", "On this board:")}
    bw = (CW - GAP * (len(boxes) - 1)) / max(1, len(boxes))
    bh = max([block_h([f"{labels[k]} {v}"], bw - 2 * PAD, SZ["body"]) + 2 * PADV for k, v in boxes] or [0])
    if boxes:
        for i, (k, v) in enumerate(boxes):
            textbox(s, ML + i * (bw + GAP), bottom - bh, bw, bh, f"**{labels[k]}** {v}", SZ["body"],
                    fill=PANEL if k == "rule" else BANNER, name=k)
        bottom -= bh + GAP
    if sp.get("image"):
        fw = CW * sp.get("image_frac", 0.45)
        tw = CW - fw - GAP
        textbox(s, ML, y, tw, bottom - y, sp["points"], SZ["body"], bullet=True, name="points")
        _image(s, sp["image"], ML + tw + GAP, y, fw, bottom - y, sp.get("caption"))
    else:
        textbox(s, ML, y, CW, bottom - y, sp["points"], SZ["body"], bullet=True, name="points")
    d.track(sp, n)

def L_panels(d, sp, sec):
    """2-3 side-by-side panels, each heading + bullets (findings / consequences / ...)."""
    s, n = d.new(_title(sp), crumb=sec, source=sp.get("source"))
    y = _body_top(d, s, sp.get("lead"))
    ps = sp["panels"]; k = len(ps)
    pw = (CW - GAP * (k - 1)) / k
    avail = _bottom(sp) - y
    ph = min(avail, max(panel_h(pw, p["head"], p["items"], p.get("bullet", True)) for p in ps))
    if max(panel_h(pw, p["head"], p["items"], p.get("bullet", True)) for p in ps) > avail:
        ph = avail
    for i, p in enumerate(ps):
        panel(s, ML + i * (pw + GAP), y, pw, ph, p["head"], p["items"],
              fill=PANEL if i % 2 == 0 else None, line=None if i % 2 == 0 else RGBColor(0x40, 0x40, 0x40),
              name=f"panel{i}", bullet=p.get("bullet", True))
    d.track(sp, n)

def _image(s, path, x, y, w, h, caption=None):
    from PIL import Image
    ch = 0
    if caption:
        ch = block_h([caption], w - 2 * PAD, SZ["src"]) + 2 * PADV
        textbox(s, x, y + h - ch, w, ch, caption, SZ["src"], color=GREY, italic=True, name="caption")
    ih = h - ch - (0.05 if caption else 0)
    iw0, ih0 = Image.open(path).size
    sc = min(w / iw0, ih / ih0)
    pw, ph = iw0 * sc, ih0 * sc
    s.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (ih - ph) / 2), Inches(pw), Inches(ph))

def L_figure(d, sp, sec):
    s, n = d.new(_title(sp), crumb=sec, source=sp.get("source"))
    y = _body_top(d, s, sp.get("lead"))
    bottom = _bottom(sp)
    if sp.get("side"):
        sw = CW * sp.get("side_frac", 0.32)
        _image(s, sp["image"], ML, y, CW - sw - GAP, bottom - y, sp.get("caption"))
        yy = y
        for blk in sp["side"]:
            hh = panel_h(sw, blk["head"], blk["items"], blk.get("bullet", True), mono=blk.get("mono", False))
            if yy + hh > bottom:
                raise FitError(f"figure side panel '{blk['head']}' overflows by {yy + hh - bottom:.2f} in")
            panel(s, ML + CW - sw, yy, sw, hh, blk["head"], blk["items"], blk.get("bullet", True), fill=None,
                  name="side-" + blk["head"], mono=blk.get("mono", False))
            yy += hh + 0.08
    else:
        _image(s, sp["image"], ML, y, CW, bottom - y, sp.get("caption"))
    d.track(sp, n)

def L_table(d, sp, sec, kind="table"):
    """Paginating table. Continuations get '(k of N)'."""
    note = sp.get("note")
    probe_bottom = _bottom(sp)
    nh = block_h([note], CW - 2 * PAD, SZ["small"]) + 2 * PADV + 0.08 if note else 0
    lead_h = (block_h([sp["lead"]], CW - 2 * PAD, SZ["lead"]) + 2 * PADV + 0.12) if sp.get("lead") else 0
    avail = probe_bottom - BODY_Y - lead_h - nh
    pt = sp.get("pt", SZ["table"])
    chunks = split_rows(sp["header"], sp["rows"], CW, pt, avail, sp.get("widths"))
    for i, ch in enumerate(chunks):
        t = _title(sp) + (f"  ({i + 1} of {len(chunks)})" if len(chunks) > 1 else "")
        s, n = d.new(t, crumb=f"{sec}  ·  {kind}", source=sp.get("source"))
        y = _body_top(d, s, sp.get("lead") if i == 0 else None) if i == 0 else BODY_Y
        th = add_table(s, ML, y, CW, sp["header"], ch, pt, sp.get("widths"))
        if note:
            textbox(s, ML, y + th + 0.08, CW, nh - 0.08, note, SZ["small"], color=GREY, name="note")
        if i == 0:
            d.track(sp, n)

def L_checklist(d, sp, sec):
    sp = dict(sp, header=sp.get("header", ["#", "Check", "How", "See"]),
              rows=[[str(i + 1)] + list(r) for i, r in enumerate(sp["rows"])],
              widths=sp.get("widths", [0.4, 5, 3.5, 1.2]))
    L_table(d, sp, sec, "checklist")

def L_code(d, sp, sec):
    s, n = d.new(_title(sp), crumb=sec, source=sp.get("source"))
    y = _body_top(d, s, sp.get("lead"))
    bottom = _bottom(sp)
    cw = CW * sp.get("code_frac", 0.55)
    lines = sp["code"].split("\n")
    ch = min(bottom - y, block_h(lines, cw - 2 * PAD, SZ["mono"], mono=True) + 2 * PADV)
    if block_h(lines, cw - 2 * PAD, SZ["mono"], mono=True) + 2 * PADV > bottom - y:
        ch = bottom - y
    textbox(s, ML, y, cw, ch, lines, SZ["mono"], mono=True, fill=PANEL, name="code")
    if sp.get("rows"):
        x = ML + cw + GAP
        add_table(s, x, y, CW - cw - GAP, sp["header"], sp["rows"], SZ["table"], sp.get("widths"))
    d.track(sp, n)

def L_references(d, sp, sec):
    refs = sp["refs"]
    items = [f"**[{i + 1}]** {r}" for i, r in enumerate(refs)]
    pages, cur = [], []
    avail = BODY_B - BODY_Y
    for it in items:
        if cur and block_h(cur + [it], CW - 2 * PAD, SZ["small"]) + 2 * PADV > avail:
            pages.append(cur); cur = []
        cur.append(it)
    pages.append(cur)
    for i, pg in enumerate(pages):
        t = sp.get("title", "References") + (f" ({i + 1} of {len(pages)})" if len(pages) > 1 else "")
        s, n = d.new(t, crumb=f"{sec}  ·  numbered as cited; each says how far it was read")
        textbox(s, ML, BODY_Y, CW, avail, pg, SZ["small"], name="refs")
        if i == 0:
            d.track(sp, n)
    d.nrefs = len(refs)

LAYOUTS = dict(cover=L_cover, section=L_section, decision=L_decision, concept=L_concept, panels=L_panels,
               figure=L_figure, table=L_table, checklist=L_checklist, code=L_code, references=L_references)

def _drop_after(prs, keep):
    sldIdLst = prs.slides._sldIdLst
    for sldId in list(sldIdLst)[keep:]:
        prs.part.drop_rel(sldId.rId); sldIdLst.remove(sldId)

def build(spec, out):
    d = Deck(spec["meta"])
    errors = []
    toc_slot = None
    sec = ""
    for i, sp in enumerate(spec["slides"]):
        if sp["layout"] == "contents":
            s, n = d.new("Contents", crumb="Front")
            toc_slot = (s, n); continue
        if sp["layout"] == "section":
            sec = sp.get("crumb", sp["title"])
            d.toc.append([sp["title"], len(d.prs.slides) + 1, []])
        before = len(d.prs.slides)
        try:
            LAYOUTS[sp["layout"]](d, sp, sec)
        except FitError as e:
            _drop_after(d.prs, before)
            errors.append(f"slide spec #{i} ({sp.get('id', '')} {sp.get('title', '')[:40]}): {e}")
            continue
        if d.toc and sp.get("id"):
            d.toc[-1][2].append(sp["id"])
    if toc_slot:
        rows = []
        for k, (title, first, ids) in enumerate(d.toc):
            nxt = d.toc[k + 1][1] - 1 if k + 1 < len(d.toc) else len(d.prs.slides)
            rows.append([title, f"{first}-{nxt}", ", ".join(ids) or "-"])
        add_table(toc_slot[0], ML, BODY_Y, CW, ["Part", "Slides", "Inside"], rows, SZ["table"], widths=[3, 0.8, 7])
    # cross-reference and citation checks
    warn = []
    nrefs = getattr(d, "nrefs", 0)
    for c in sorted(d.cites):
        if nrefs and c > nrefs:
            warn.append(f"citation [{c}] has no reference entry")
    if nrefs:
        unused = sorted(set(range(1, nrefs + 1)) - d.cites)
        if unused:
            warn.append(f"references never cited: {unused}")
    d.prs.save(out)
    return errors, warn, d.index

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    errs, warns, idx = build(spec, sys.argv[2])
    for w in warns:
        print("WARN ", w)
    for e in errs:
        print("ERROR", e)
    print(f"built {sys.argv[2]}: {len(idx)} ids, {len(errs)} errors, {len(warns)} warnings")
    sys.exit(1 if errs else 0)
```

## deckcheck.py

```python
#!/usr/bin/env python3
"""deckcheck: static lint + LibreOffice render + contact sheets for any .pptx.

usage: python3 deckcheck.py deck.pptx outdir [--dpi 60]
Writes outdir/sheet_N.png (12 slides each) and prints issues. Exit 1 on hard issues.
"""
import os, subprocess, sys, glob, shutil
from pptx import Presentation
from PIL import Image, ImageDraw

E = 914400

def lint(path):
    prs = Presentation(path)
    W, H = prs.slide_width, prs.slide_height
    hard, soft = [], []
    for i, s in enumerate(prs.slides, 1):
        boxes, words = [], 0
        for sh in s.shapes:
            if sh.width is None:
                continue
            l, t, r, b = sh.left, sh.top, sh.left + sh.width, sh.top + sh.height
            if l < -E * 0.01 or t < -E * 0.01 or r > W * 1.002 or b > H * 1.002:
                hard.append(f"slide {i}: '{sh.name}' extends off the slide")
            if sh.has_text_frame and sh.text_frame.text.strip():
                words += len(sh.text_frame.text.split())
                sizes = [r_.font.size.pt for p in sh.text_frame.paragraphs for r_ in p.runs if r_.font.size]
                if sizes and min(sizes) < 8:
                    hard.append(f"slide {i}: '{sh.name}' uses {min(sizes)} pt (< 8 pt)")
                elif sizes and min(sizes) < 9.5 and sh.name not in ("footer", "pageno", "crumb", "source", "caption"):
                    soft.append(f"slide {i}: '{sh.name}' body text at {min(sizes)} pt")
                boxes.append((sh.name, l, t, r, b))
            if sh.has_table:
                words += sum(len(c.text.split()) for row in sh.table.rows for c in row.cells)
                boxes.append((sh.name, l, t, r, b))
        for a in range(len(boxes)):
            for c in range(a + 1, len(boxes)):
                A, B = boxes[a], boxes[c]
                ix = min(A[3], B[3]) - max(A[1], B[1]); iy = min(A[4], B[4]) - max(A[2], B[2])
                if ix > E * 0.02 and iy > E * 0.02:
                    hard.append(f"slide {i}: '{A[0]}' overlaps '{B[0]}'")
        if words > 200:
            soft.append(f"slide {i}: {words} words (reading-deck cap ~200; consider splitting)")
    return hard, soft

def render(path, outdir, dpi=60):
    os.makedirs(outdir, exist_ok=True)
    for f in glob.glob(os.path.join(outdir, "*.png")):
        os.remove(f)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", outdir, path],
                   capture_output=True, timeout=300)
    pdf = os.path.join(outdir, os.path.splitext(os.path.basename(path))[0] + ".pdf")
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", pdf, os.path.join(outdir, "s")], check=True)
    pngs = sorted(glob.glob(os.path.join(outdir, "s-*.png")))
    ims = [Image.open(p) for p in pngs]
    w, h = ims[0].size
    sheets = []
    for k in range(0, len(ims), 12):
        sheet = Image.new("RGB", (w * 3 + 40, h * 4 + 50), (90, 90, 90))
        dr = ImageDraw.Draw(sheet)
        for j, im in enumerate(ims[k:k + 12]):
            x, y = 10 + (j % 3) * (w + 10), 10 + (j // 3) * (h + 10)
            sheet.paste(im, (x, y)); dr.text((x + 4, y + 2), str(k + j + 1), fill=(255, 0, 0))
        out = os.path.join(outdir, f"sheet_{k // 12 + 1}.png"); sheet.save(out); sheets.append(out)
    return pdf, pngs, sheets

if __name__ == "__main__":
    deck, outdir = sys.argv[1], sys.argv[2]
    dpi = int(sys.argv[sys.argv.index("--dpi") + 1]) if "--dpi" in sys.argv else 60
    hard, soft = lint(deck)
    for x in hard: print("HARD", x)
    for x in soft: print("SOFT", x)
    pdf, pngs, sheets = render(deck, outdir, dpi)
    print(f"rendered {len(pngs)} slides -> {pdf}; contact sheets: {', '.join(sheets)}")
    sys.exit(1 if hard else 0)
```

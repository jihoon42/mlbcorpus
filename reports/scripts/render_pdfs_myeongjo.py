"""나눔명조 학술·정책 보고서 출판 조판기 (Booktabs + Monograph 스타일, 2-Pass 목차 정합).

기존 산출물(01_*.pdf, 02_*.pdf)을 건드리지 않고,
나눔명조(Nanum Myeongjo) 기반의 학술 단행본·정책 연구보고서 판형으로
01_*_myeongjo.pdf 및 02_*_myeongjo.pdf를 별도 생성한다.
"""
from __future__ import annotations

import base64
import html
import re
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"


def parse_frontmatter(md: str):
    meta = {}
    body = md
    if md.startswith("---\n"):
        end = md.find("\n---\n", 4)
        if end != -1:
            for line in md[4:end].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"').strip("'")
            body = md[end + 5:].lstrip()
    return meta, body


def img_to_data_uri(rel_path: str) -> str:
    p = (REPORTS / rel_path).resolve()
    if not p.exists():
        return ""
    mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def strip_md_inline(text: str) -> str:
    s = re.sub(r"`([^`]+)`", r"\1", text)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", s)
    s = s.replace("$N_{\\text{eff}}$", "Neff")
    return s


def inline_md(text: str) -> str:
    s = html.escape(text)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*\*([^*]+)\*\*\*", r"<strong><em>\1</em></strong>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    s = s.replace("$N_{\\text{eff}} = \\exp(H)$", "<em>N</em><sub>eff</sub> = exp(<em>H</em>)")
    s = s.replace("$N_{\\text{eff}}=n$", "<em>N</em><sub>eff</sub> = <em>n</em>")
    s = s.replace("$N_{\\text{eff}} \\ge 25$", "<em>N</em><sub>eff</sub> ≥ 25")
    s = s.replace("$N_{\\text{eff}}$", "<em>N</em><sub>eff</sub>")
    s = s.replace("$n$", "<em>n</em>")
    s = s.replace("&lt;br&gt;", "<br>")
    return s


def css_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def split_table_caption(t_cap: str):
    """'표 3-1. 제목 (... , 출처: ...)'를 (번호, 제목, 출처 주석)으로 정교하게 분리한다."""
    source_note = ""
    main = t_cap.strip()
    # 1) 단독 '(출처: ...)' 분리
    m_src = re.search(r"\s*\(출처:\s*([^)]+)\)\s*$", main)
    if m_src:
        source_note = m_src.group(1).strip()
        main = main[:m_src.start()].strip()
    else:
        # 2) '(2025~2026 ..., 출처: ...)' 형태 처리
        m_src2 = re.search(r",\s*출처:\s*([^)]+)\)\s*$", main)
        if m_src2:
            source_note = m_src2.group(1).strip()
            main = main[:m_src2.start()].strip() + ")"
    m_num = re.match(r"^(표\s+\d+-\d+)\.\s*(.+)$", main)
    if m_num:
        return m_num.group(1), m_num.group(2).strip(), source_note
    return "", main, source_note


def format_fig_caption(cap: str):
    m = re.match(r"^(그림\s+\d+-\d+)\.\s*(.+)$", cap.strip())
    if m:
        return f"<span class='cap-label'>〈{html.escape(m.group(1))}〉</span> {inline_md(m.group(2).strip())}"
    return inline_md(cap)


def md_to_blocks(body: str):
    lines = body.splitlines()
    sections = []
    cur_h1 = None
    cur_lines = []
    for line in lines:
        if line.startswith("# "):
            if cur_h1 is not None:
                sections.append((cur_h1, cur_lines))
            cur_h1 = line[2:].strip()
            cur_lines = []
        else:
            cur_lines.append(line)
    if cur_h1 is not None:
        sections.append((cur_h1, cur_lines))

    toc_items = []
    fig_items = []
    tbl_items = []

    def render_lines(slines, collect_toc=True):
        out = []
        idx = 0
        m = len(slines)
        while idx < m:
            ln = slines[idx]
            st = ln.strip()
            if not st or st == "---":
                idx += 1
                continue

            # Fenced code block
            if st.startswith("```"):
                lang = st[3:].strip()
                idx += 1
                code_lines = []
                while idx < m and not slines[idx].strip().startswith("```"):
                    code_lines.append(slines[idx])
                    idx += 1
                if idx < m:
                    idx += 1
                lang_head = f'<div class="code-head">API 응답 규격 예시 ({html.escape(lang.upper())})</div>' if lang else ""
                code_body = html.escape("\n".join(code_lines))
                out.append(
                    f'<div class="code-wrap">{lang_head}'
                    f'<pre class="code-block"><code>{code_body}</code></pre>'
                    f'</div>'
                )
                continue

            # H2 / H3
            if st.startswith("## "):
                txt = st[3:].strip()
                if collect_toc:
                    toc_items.append({"level": 2, "title": txt})
                if "참고문헌" in txt:
                    out.append(f'<div class="refs-sec"><h2>{inline_md(txt)}</h2>')
                    idx += 1
                    rest = render_lines(slines[idx:], collect_toc=collect_toc)
                    out.append(rest)
                    out.append("</div>")
                    break
                out.append(f"<h2>{inline_md(txt)}</h2>")
                idx += 1
                continue
            if st.startswith("### "):
                txt = st[4:].strip()
                out.append(f"<h3>{inline_md(txt)}</h3>")
                idx += 1
                continue

            # Figure ![caption](path)
            m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", st)
            if m_img:
                cap, path = m_img.group(1).strip(), m_img.group(2).strip()
                uri = img_to_data_uri(path)
                if collect_toc:
                    fig_items.append({"caption": cap})
                out.append(
                    f'<figure class="fig-block">'
                    f'<img src="{uri}" alt="{html.escape(cap)}" />'
                    f'<figcaption>{format_fig_caption(cap)}</figcaption>'
                    f'</figure>'
                )
                idx += 1
                continue

            # Callout blockquote -> 학술·정책 보고서 요약/시사점 박스
            if st.startswith(">"):
                q_lines = []
                while idx < m and slines[idx].strip().startswith(">"):
                    q_lines.append(slines[idx].strip()[1:].lstrip())
                    idx += 1
                kind = "note"
                if q_lines and q_lines[0].startswith("[!"):
                    tag = q_lines[0].strip("[]!").lower()
                    kind = tag if tag in ("key", "insight", "warning") else "note"
                    q_lines = q_lines[1:]
                inner_html = render_lines(q_lines, collect_toc=False)
                out.append(f'<aside class="editorial-box {kind}">{inner_html}</aside>')
                continue

            # Markdown Table -> 학술 Booktabs 3선 표 (제목 상단, 자료 출처 하단)
            if st.startswith("|") and idx + 1 < m and re.match(r"^\|[\s\-:|]+\|$", slines[idx + 1].strip()):
                header_cells = [c.strip() for c in st.strip("|").split("|")]
                idx += 2
                rows = []
                while idx < m and slines[idx].strip().startswith("|"):
                    rows.append([c.strip() for c in slines[idx].strip().strip("|").split("|")])
                    idx += 1
                t_cap = ""
                if idx < m and re.match(r"^\*표\s+.+\*$", slines[idx].strip()):
                    t_cap = slines[idx].strip()[1:-1]
                    idx += 1
                elif idx + 1 < m and not slines[idx].strip() and re.match(r"^\*표\s+.+\*$", slines[idx + 1].strip()):
                    t_cap = slines[idx + 1].strip()[1:-1]
                    idx += 2

                tbl_top_html = ""
                tbl_src_html = ""
                if t_cap:
                    t_num, t_title, t_src = split_table_caption(t_cap)
                    short_toc = f"{t_num}. {t_title}" if t_num else t_title
                    if collect_toc:
                        tbl_items.append({"caption": t_cap, "short": short_toc, "title_only": t_title})
                    if t_num:
                        tbl_top_html = f'<div class="tbl-title"><span class="cap-label">〈{html.escape(t_num)}〉</span> {inline_md(t_title)}</div>'
                    else:
                        tbl_top_html = f'<div class="tbl-title">{inline_md(t_title)}</div>'
                    if t_src:
                        tbl_src_html = f'<div class="tbl-src">자료: {inline_md(t_src)}</div>'

                ths = "".join(f"<th>{inline_md(c)}</th>" for c in header_cells)
                trs = "".join(
                    "<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in r) + "</tr>"
                    for r in rows
                )
                out.append(
                    f'<div class="tbl-wrap">'
                    f'{tbl_top_html}'
                    f'<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>'
                    f'{tbl_src_html}'
                    f'</div>'
                )
                continue

            # Unordered list
            if st.startswith("- "):
                items = []
                while idx < m and slines[idx].strip().startswith("- "):
                    items.append(slines[idx].strip()[2:].strip())
                    idx += 1
                lis = "".join(f"<li>{inline_md(it)}</li>" for it in items)
                out.append(f"<ul>{lis}</ul>")
                continue

            # Ordered list (start 번호 유지)
            m_ol = re.match(r"^(\d+)\.\s+", st)
            if m_ol:
                start_num = int(m_ol.group(1))
                items = []
                while idx < m and re.match(r"^\d+\.\s+", slines[idx].strip()):
                    items.append(re.sub(r"^\d+\.\s+", "", slines[idx].strip()))
                    idx += 1
                lis = "".join(f"<li>{inline_md(it)}</li>" for it in items)
                start_attr = f' start="{start_num}"' if start_num != 1 else ""
                out.append(f"<ol{start_attr}>{lis}</ol>")
                continue

            # Regular paragraph
            p_lines = [st]
            idx += 1
            while idx < m:
                nx = slines[idx].strip()
                if (
                    not nx
                    or nx == "---"
                    or nx.startswith(("#", ">", "|", "- ", "![", "```"))
                    or re.match(r"^\d+\.\s+", nx)
                    or re.match(r"^\*표\s+.+\*$", nx)
                ):
                    break
                p_lines.append(nx)
                idx += 1
            out.append(f"<p>{inline_md(' '.join(p_lines))}</p>")

        return "\n".join(out)

    summary_html = ""
    body_blocks = []
    for title, slines in sections:
        if title.startswith("요약문"):
            summary_html = render_lines(slines, collect_toc=False)
        else:
            toc_items.append({"level": 1, "title": title})
            m_ch = re.match(r"^(\d+)장\.\s*(.+)$", title)
            if m_ch:
                ch_n, ch_rest = m_ch.group(1), m_ch.group(2)
                head_html = (
                    f'<header class="ch-head">'
                    f'<div class="ch-kicker">제 {html.escape(ch_n)} 장</div>'
                    f'<h1 class="ch-title">{inline_md(ch_rest)}</h1>'
                    f'</header>'
                )
            else:
                head_html = f'<header class="ch-head"><h1 class="ch-title">{inline_md(title)}</h1></header>'
            content_html = render_lines(slines, collect_toc=True)
            body_blocks.append(f'<section class="chapter">{head_html}\n{content_html}</section>')

    return summary_html, "\n".join(body_blocks), toc_items, fig_items, tbl_items


BASE_CSS = """
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  font-family: "Nanum Myeongjo", "나눔명조", "AppleMyungjo", Georgia, serif;
  font-size: 10pt;
  line-height: 1.80;
  color: #1f1f1f;
  background: #ffffff;
  word-break: keep-all;
  overflow-wrap: break-word;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}

/* ---------- 학술·정책 단행본 표지 (Monograph Cover) ---------- */
.cover {
  page-break-after: always;
  width: 210mm;
  height: 297mm;
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 28mm 24mm 26mm 36mm;
  background: #fbfaf6;
  color: #162740;
  overflow: hidden;
}
.cover::before {
  content: "";
  position: absolute;
  left: 0; top: 0; bottom: 0;
  width: 14mm;
  background: #162740;
}
.cover::after {
  content: "";
  position: absolute;
  left: 15.6mm; top: 0; bottom: 0;
  width: 0.7mm;
  background: #a6844e;
}
.cov-top {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  border-bottom: 0.75pt solid #162740;
  padding-bottom: 10px;
}
.cov-series {
  font-size: 9.2pt;
  font-weight: 700;
  color: #162740;
  letter-spacing: 0.06em;
}
.cov-ver {
  font-size: 8.2pt;
  color: #6b7280;
  letter-spacing: 0.04em;
}
.cov-center {
  margin: auto 0;
  padding: 10mm 0 18mm;
}
.cov-rule-accent {
  width: 28mm;
  height: 1.8pt;
  background: #a6844e;
  margin-bottom: 20px;
}
.cov-title {
  font-family: "Nanum Myeongjo", "나눔명조", serif;
  font-size: 25.5pt;
  font-weight: 800;
  line-height: 1.38;
  letter-spacing: -0.025em;
  color: #111f33;
  margin: 0 0 20px 0;
}
.cov-sub {
  font-size: 11.4pt;
  font-weight: 400;
  line-height: 1.72;
  color: #444d5a;
  margin: 0 0 34px 0;
  max-width: 142mm;
}
.cov-recipient {
  padding: 13px 0 13px 16px;
  border-left: 2pt solid #a6844e;
  font-size: 10pt;
  color: #1f2937;
  line-height: 1.6;
}
.cov-recipient small {
  display: block;
  font-size: 7.8pt;
  font-weight: 700;
  color: #8c6b37;
  letter-spacing: 0.14em;
  margin-bottom: 4px;
}
.cov-meta {
  border-top: 1.2pt solid #162740;
  padding-top: 15px;
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 6px 20px;
  font-size: 9.4pt;
  line-height: 1.68;
  color: #374151;
}
.cov-meta strong {
  color: #111f33;
  font-weight: 800;
}
.cov-meta .right {
  text-align: right;
  color: #6b7280;
}

/* ---------- 앞부분 (요약문 · 목차 · 그림 및 표 목차) ---------- */
.front-sec {
  page-break-after: always;
}
.front-head {
  text-align: center;
  padding-bottom: 11px;
  margin-bottom: 20px;
  border-bottom: 1.4pt solid #162740;
  position: relative;
}
.front-head::after {
  content: "";
  display: block;
  position: absolute;
  left: 0; right: 0; bottom: -3.2pt;
  border-bottom: 0.45pt solid #8a94a6;
}
.front-head small {
  display: block;
  font-size: 7.8pt;
  letter-spacing: 0.22em;
  color: #8c6b37;
  text-transform: uppercase;
  margin-bottom: 4px;
}
.front-head h1 {
  margin: 0;
  font-size: 16.5pt;
  font-weight: 800;
  color: #111f33;
  letter-spacing: 0.08em;
}

.toc-list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.toc-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin: 4.5px 0;
}
.toc-row.lvl1 {
  margin-top: 12px;
  font-weight: 800;
  font-size: 10pt;
  color: #111f33;
}
.toc-row.lvl2 {
  padding-left: 18px;
  font-size: 9pt;
  color: #333333;
}
.toc-dots {
  flex: 1;
  border-bottom: 0.6pt dotted #9ca3af;
  margin: 0 5px;
  transform: translateY(-3px);
}
.toc-pg {
  font-variant-numeric: tabular-nums;
  font-weight: 700;
  color: #162740;
  font-size: 9pt;
}
.toc-subhead {
  margin: 22px 0 9px;
  padding-bottom: 4px;
  border-bottom: 0.8pt solid #162740;
  font-size: 10.2pt;
  font-weight: 800;
  color: #162740;
  break-after: avoid;
}
.toc-subhead:first-of-type {
  margin-top: 2px;
}
.fig-toc-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 8.35pt;
  color: #333333;
  margin: 5px 0;
}

/* ---------- 요약문 1쪽 정밀 조판 ---------- */
.summary-sec {
  font-size: 9.35pt;
  line-height: 1.69;
}
.summary-sec .front-head {
  margin-bottom: 14px;
  padding-bottom: 9px;
}
.summary-sec .editorial-box {
  margin: 10px 0 11px;
  padding: 10px 14px;
  font-size: 8.65pt;
  line-height: 1.56;
}
.summary-sec .editorial-box li {
  margin-bottom: 3px;
}

/* ---------- 참고문헌 학술 소형 조판 ---------- */
.refs-sec {
  font-size: 8.85pt;
  line-height: 1.58;
}
.refs-sec h3 {
  font-size: 9.5pt;
  margin: 10px 0 4px;
}
.refs-sec ol {
  margin: 4px 0 7px;
}
.refs-sec li {
  margin-bottom: 2.8px;
  text-align: left;
}

/* ---------- 본문 장·절 ---------- */
.chapter {
  page-break-before: always;
}
.ch-head {
  padding-bottom: 11px;
  margin-bottom: 18px;
  border-bottom: 1.4pt solid #162740;
  position: relative;
  break-after: avoid;
}
.ch-head::after {
  content: "";
  display: block;
  position: absolute;
  left: 0; right: 0; bottom: -3.2pt;
  border-bottom: 0.45pt solid #8a94a6;
}
.ch-kicker {
  font-size: 8.6pt;
  font-weight: 700;
  color: #8c6b37;
  letter-spacing: 0.24em;
  margin-bottom: 5px;
}
.ch-title {
  margin: 0;
  font-size: 16.5pt;
  font-weight: 800;
  color: #111f33;
  line-height: 1.36;
  letter-spacing: -0.02em;
}

h2 {
  margin: 20px 0 9px;
  padding-bottom: 4px;
  border-bottom: 0.5pt solid #cbd2dc;
  font-size: 11.8pt;
  font-weight: 800;
  color: #162740;
  line-height: 1.4;
  break-after: avoid;
}
h3 {
  margin: 14px 0 6px;
  font-size: 10.2pt;
  font-weight: 800;
  color: #26384d;
  break-after: avoid;
}

/* 한국어 단행본·학술지 문단 조판: 연속 문단 첫 줄 들여쓰기 */
p {
  margin: 0 0 7px;
  text-align: justify;
  text-indent: 0;
}
p + p {
  text-indent: 1em;
}
ul, ol {
  margin: 6px 0 11px;
  padding-left: 20px;
}
li {
  margin-bottom: 4.5px;
  text-align: justify;
}
strong {
  color: #111827;
  font-weight: 800;
}
em {
  font-style: italic;
}

/* 기술 식별자 전용: 마크다운 회색 알약 제거, 절제된 인쇄체 모노스페이스 */
code {
  font-family: "SF Mono", Menlo, Consolas, monospace;
  font-size: 8.3pt;
  color: #2b4560;
  background: transparent;
  padding: 0 1px;
}

/* ---------- 학술·정책 보고서 요약·시사점 박스 ---------- */
.editorial-box {
  margin: 14px 0 16px;
  padding: 13px 17px;
  background: #f9f8f4;
  border-top: 1.1pt solid #162740;
  border-bottom: 0.7pt solid #162740;
  break-inside: avoid;
  font-size: 9.2pt;
  line-height: 1.72;
}
.editorial-box.insight {
  background: #f7f8fa;
  border-top-color: #8c6b37;
  border-bottom-color: #8c6b37;
}
.editorial-box p {
  text-indent: 0;
  margin-bottom: 6px;
}
.editorial-box p:last-child,
.editorial-box ol:last-child,
.editorial-box ul:last-child {
  margin-bottom: 0;
}

/* ---------- 기술 명세 코드 블록 (인쇄 부록 스타일) ---------- */
.code-wrap {
  margin: 13px 0 15px;
  break-inside: avoid;
}
.code-head {
  font-size: 8.2pt;
  font-weight: 800;
  color: #162740;
  padding: 5px 10px;
  background: #f1f0ea;
  border-top: 1.1pt solid #162740;
  border-bottom: 0.5pt solid #cbd2dc;
}
.code-block {
  margin: 0;
  padding: 11px 13px;
  background: #faf9f6;
  border-bottom: 1pt solid #162740;
  color: #1f2937;
  font-family: "SF Mono", Menlo, Consolas, monospace;
  font-size: 7.7pt;
  line-height: 1.50;
  white-space: pre-wrap;
  word-break: break-all;
}
.code-block code {
  color: inherit;
  font-size: inherit;
  padding: 0;
}

/* ---------- Booktabs 3선 학술 표 ---------- */
.tbl-wrap {
  margin: 14px 0 16px;
  break-inside: avoid;
}
.tbl-title {
  margin-bottom: 6px;
  font-size: 8.7pt;
  font-weight: 700;
  color: #162740;
  text-align: left;
  line-height: 1.45;
}
.cap-label {
  font-weight: 800;
  color: #162740;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 8.2pt;
  line-height: 1.52;
  border-top: 1.4pt solid #162740;
  border-bottom: 1.2pt solid #162740;
}
thead th {
  background: #f5f4ef;
  color: #111f33;
  font-weight: 800;
  text-align: left;
  padding: 6.5px 7px;
  border-top: none;
  border-left: none;
  border-right: none;
  border-bottom: 0.8pt solid #162740;
}
thead th strong {
  color: #111f33;
}
tbody td {
  padding: 6px 7px;
  border-left: none;
  border-right: none;
  border-bottom: 0.4pt solid #dcdad2;
  vertical-align: top;
  color: #222222;
}
tbody tr:last-child td {
  border-bottom: none;
}
.tbl-src {
  margin-top: 5px;
  font-size: 7.7pt;
  color: #5b6370;
  text-align: left;
}

/* ---------- 인쇄 단행본 스타일 그림 ---------- */
.fig-block {
  margin: 15px 0 17px;
  padding: 4px 0;
  text-align: center;
  break-inside: avoid;
}
.fig-block img {
  display: block;
  width: 98%;
  height: auto;
  max-height: 114mm;
  object-fit: contain;
  margin: 0 auto;
}
.fig-block figcaption {
  margin-top: 7px;
  font-size: 8.4pt;
  color: #333333;
  line-height: 1.45;
}
"""


def build_page_css(meta: dict) -> str:
    h_left = css_escape(meta.get("doc_type", ""))
    h_right = css_escape(meta.get("title", ""))
    return f"""
@page {{
  size: A4;
  margin: 23mm 21mm 23mm 21mm;
  @top-left {{
    content: "{h_left}";
    font-family: "Nanum Myeongjo", "나눔명조", serif;
    font-size: 7.6pt;
    color: #5b6370;
    border-bottom: 0.45pt solid #cbd2dc;
    vertical-align: bottom;
    padding-bottom: 4px;
    margin-bottom: 6.5mm;
  }}
  @top-right {{
    content: "{h_right}";
    font-family: "Nanum Myeongjo", "나눔명조", serif;
    font-size: 7.6pt;
    color: #5b6370;
    border-bottom: 0.45pt solid #cbd2dc;
    vertical-align: bottom;
    padding-bottom: 4px;
    margin-bottom: 6.5mm;
  }}
  @bottom-center {{
    content: "- " counter(page) " -";
    font-family: "Nanum Myeongjo", "나눔명조", serif;
    font-size: 8.4pt;
    color: #374151;
    vertical-align: top;
    padding-top: 4px;
    margin-top: 5mm;
  }}
}}
@page :first {{
  margin: 0;
  @top-left {{ content: none; border: none; }}
  @top-right {{ content: none; border: none; }}
  @bottom-center {{ content: none; border: none; }}
}}
"""


def build_html(meta, summary_html, body_html, toc_items, fig_items, tbl_items, page_map=None):
    page_map = page_map or {}

    def fmt_pg(key):
        return str(page_map.get(key, "-"))

    toc_html = "".join(
        f'<li class="toc-row lvl{it["level"]}">'
        f'<span>{inline_md(it["title"])}</span>'
        f'<span class="toc-dots"></span>'
        f'<span class="toc-pg">{fmt_pg("toc:" + it["title"])}</span>'
        f'</li>'
        for it in toc_items
    )
    fig_toc_html = "".join(
        f'<li class="fig-toc-row">'
        f'<span>{inline_md(it["caption"])}</span>'
        f'<span class="toc-dots"></span>'
        f'<span class="toc-pg">{fmt_pg("fig:" + it["caption"])}</span>'
        f'</li>'
        for it in fig_items
    )
    tbl_toc_html = "".join(
        f'<li class="fig-toc-row">'
        f'<span>{inline_md(it["short"])}</span>'
        f'<span class="toc-dots"></span>'
        f'<span class="toc-pg">{fmt_pg("tbl:" + it["caption"])}</span>'
        f'</li>'
        for it in tbl_items
    )

    page_css = build_page_css(meta)

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<title>{html.escape(meta.get("title", "Report"))}</title>
<style>{page_css}\n{BASE_CSS}</style>
</head>
<body>
  <section class="cover">
    <div class="cov-top">
      <span class="cov-series">{html.escape(meta.get("doc_type", ""))}</span>
      <span class="cov-ver">{html.escape(meta.get("version", ""))}</span>
    </div>
    <div class="cov-center">
      <div class="cov-rule-accent"></div>
      <h1 class="cov-title">{html.escape(meta.get("title", ""))}</h1>
      <p class="cov-sub">{html.escape(meta.get("subtitle", ""))}</p>
      <div class="cov-recipient">
        <small>PROPOSED TO</small>
        {html.escape(meta.get("recipient", ""))}
      </div>
    </div>
    <div class="cov-meta">
      <div>
        <strong>{html.escape(meta.get("affiliation", ""))}</strong><br />
        연구진: {html.escape(meta.get("authors", ""))}
      </div>
      <div class="right">
        발행일: {html.escape(meta.get("date", ""))}<br />
        Play-by-Word 연구 보고서
      </div>
    </div>
  </section>

  <section class="front-sec summary-sec">
    <div class="front-head">
      <small>Executive Summary</small>
      <h1>요 약 문</h1>
    </div>
    {summary_html}
  </section>

  <section class="front-sec">
    <div class="front-head">
      <small>Table of Contents</small>
      <h1>목 차</h1>
    </div>
    <ul class="toc-list">{toc_html}</ul>
  </section>

  <section class="front-sec">
    <div class="front-head">
      <small>List of Figures &amp; Tables</small>
      <h1>그림 및 표 목차</h1>
    </div>
    <div class="toc-subhead">그림 목차</div>
    <ul class="toc-list">{fig_toc_html}</ul>
    <div class="toc-subhead">표 목차</div>
    <ul class="toc-list">{tbl_toc_html}</ul>
  </section>

  {body_html}
</body>
</html>
"""


def find_page_numbers(pdf_path: Path, toc_items, fig_items, tbl_items):
    txt = subprocess.check_output(["pdftotext", str(pdf_path), "-"], text=True)
    pages = txt.split("\f")
    body_start = 4
    for idx, p in enumerate(pages, start=1):
        if ("제 1 장" in p or "제1장" in p) and idx >= 4 and "목 차" not in p[:160]:
            body_start = idx
            break

    norm = lambda s: re.sub(r"\s+", "", strip_md_inline(s))
    norm_pages = [norm(p) for p in pages]
    page_map = {}

    for it in toc_items:
        key_txt = re.sub(r"^\d+장\.\s*", "", it["title"])
        needle = norm(key_txt)[:22]
        found = None
        for pno in range(body_start, len(norm_pages) + 1):
            if needle and needle in norm_pages[pno - 1]:
                found = pno
                break
        if found:
            page_map["toc:" + it["title"]] = found

    for it in fig_items:
        # '그림 1-1. 제목' -> 본문은 '〈그림 1-1〉 제목'으로 렌더되므로 제목 본문으로 매칭
        fig_body = re.sub(r"^그림\s+\d+-\d+\.\s*", "", it["caption"])
        needle = norm(fig_body)[:22]
        found = None
        for pno in range(body_start, len(norm_pages) + 1):
            if needle and needle in norm_pages[pno - 1]:
                found = pno
                break
        if found:
            page_map["fig:" + it["caption"]] = found

    for it in tbl_items:
        needle = norm(it["title_only"])[:22]
        found = None
        for pno in range(body_start, len(norm_pages) + 1):
            if needle and needle in norm_pages[pno - 1]:
                found = pno
                break
        if found:
            page_map["tbl:" + it["caption"]] = found

    total_pages = len(pages) - (1 if pages and not pages[-1].strip() else 0)
    return page_map, body_start, total_pages


def render_one(browser, md_path: Path, pdf_path: Path):
    md = md_path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(md)
    summary_html, body_html, toc_items, fig_items, tbl_items = md_to_blocks(body)

    def write_pdf(html_str: str):
        page = browser.new_page()
        page.set_content(html_str, wait_until="load")
        page.wait_for_timeout(200)
        page.pdf(
            path=str(pdf_path),
            format="A4",
            prefer_css_page_size=True,
            print_background=True,
            display_header_footer=False,
        )
        page.close()

    # Pass 1
    write_pdf(build_html(meta, summary_html, body_html, toc_items, fig_items, tbl_items))
    page_map, body_start, total_pages = find_page_numbers(pdf_path, toc_items, fig_items, tbl_items)

    # Pass 2
    write_pdf(build_html(meta, summary_html, body_html, toc_items, fig_items, tbl_items, page_map))
    _, body_start2, total_pages2 = find_page_numbers(pdf_path, toc_items, fig_items, tbl_items)
    body_pages = total_pages2 - (body_start2 - 1)
    expected = len(toc_items) + len(fig_items) + len(tbl_items)
    print(
        f"{pdf_path.name}: total={total_pages2}p (front={body_start2-1}p, body={body_pages}p), "
        f"toc_matched={len(page_map)}/{expected} "
        f"(toc={len(toc_items)}, figs={len(fig_items)}, tbls={len(tbl_items)})"
    )


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        render_one(
            browser,
            REPORTS / "01_MLB_Global_Language_Strategy_myeongjo.md",
            REPORTS / "01_MLB_Global_Language_Strategy_myeongjo.pdf",
        )
        render_one(
            browser,
            REPORTS / "02_KBO_Open_Language_Pipeline_Proposal_myeongjo.md",
            REPORTS / "02_KBO_Open_Language_Pipeline_Proposal_myeongjo.pdf",
        )
        browser.close()


if __name__ == "__main__":
    main()

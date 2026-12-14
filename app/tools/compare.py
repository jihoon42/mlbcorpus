"""예전 화면(web/)과 새 화면(app/)을 같은 경기(2026-10-28)로 열어 견준다. 옮긴 계산이 예전과 같은지 보는 점검이다.

    cd app && npm run dev                                     # 다른 터미널에서 먼저 켠다
    uv run --group web python app/tools/compare.py            # 저장소 루트에서. 전부 돌린다 (2분쯤)
    uv run --group web python app/tools/compare.py en keys    # 고른 것만

MLB Stats API를 부른다. 한 번 돌릴 때 주소 다섯 개(그날의 경기 목록 하나, 경기 자료 넷)를 한 번씩이다. 사용자가 시켰을 때만 돌린다.
응답은 이 프로세스의 메모리에 두고 두 화면에 같은 것을 돌려준다. 그래서 화면을 여러 번 열어도 더 부르지 않는다.
--cache에 저장소 밖의 폴더를 주면 받은 응답을 거기에도 두고, 다음에 돌릴 때 그것을 다시 쓴다. 이미 받아 둔 주소는 API를 부르지 않는다.
다른 날짜는 부르지 않는다. pick은 지어낸 경기 목록(팀 이름도 가짜)을 돌려주고 그 경기의 자료는 막는다.
문장은 찍지 않는다. 다른 곳이 있으면 자리와 짧은 값(표현, 상태, 숫자)만 찍는다. 파일로도 쓰지 않는다(--cache와 --shots를 줬을 때만 그 폴더에 쓴다).
--shots에 저장소 밖의 폴더를 주면 화면 그림을 남긴다. 받아 둔 응답과 그림에는 실제 문장이 있으니 저장소 안의 폴더는 받지 않는다.

고르는 이름: en(영어 전 과정과 탭), es(스페인어), both(두 언어 같이 보기), fail(API 실패와 부르지 않는 화면), narrow(좁은 화면),
mid(중간 너비), keys(키보드), motion(움직임 줄이기), beats(한 번에 움직이는 것의 수), pick(날짜와 경기 고르기),
recap(기사 화면), prep(예습 화면), quiz(문제 화면),
preview(묶은 결과. 이름을 적었을 때만 돈다. app/dist는 올려 둔 묶음이라 건드리지 않고 저장소 밖의 폴더에 묶는다:
`npx vite build --outDir <폴더> --emptyOutDir` 뒤 `npx vite preview --outDir <폴더>`를 켜 둔다)."""
import argparse, functools, hashlib, http.server, json, sys, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]

WAIT = 45_000
EXTRACT = """() => {
  const txt = n => (n ? n.textContent : null), norm = s => (s == null ? null : s.replace(/\\s+/g, " ").trim());
  const halves = [...document.querySelectorAll(".half")].map(h => ({ key: h.dataset.h, head: norm(txt(h.querySelector("h3"))),
    pas: [...h.querySelectorAll(".pa")].map(pa => ({ no: txt(pa.querySelector(".no")), sc: pa.classList.contains("sc"), cap: !!pa.querySelector(".capb"),
      capt: txt(pa.querySelector(".capt")), ans: norm(txt(pa.querySelector(".ans, .ansv"))),
      sents: [...pa.querySelectorAll("[data-s]")].map(s => ({ key: s.dataset.s, cls: [...s.classList].filter(c => c !== "").sort().join(" "), lang: s.lang, text: s.textContent,
        units: [...s.querySelectorAll(".u")].map(u => [u.dataset.id, u.textContent, ["new", "study", "known"].find(c => u.classList.contains(c)), u.dataset.o || "", u.classList.contains("sel")]),
        basics: [...s.querySelectorAll(".b")].map(b => [b.dataset.b, b.textContent]) })) })),
    hend: norm(txt(h.querySelector(".hend"))) }));
  const m = document.querySelector(".meter");
  const head = { title: norm(txt(document.querySelector(".ghead h2"))), date: txt(document.querySelector(".gd")),
    line: [...document.querySelectorAll(".line tr")].map(tr => [...tr.children].map(td => td.textContent + (td.querySelector(".rd") ? "*" : "") + (td.className ? "." + td.className : ""))),
    lnote: txt(document.querySelector(".lnote")), meterH: m && txt(m.querySelector("h3")), cnt: m && norm(txt(m.querySelector(".cnt"))), rd: m && norm(txt(m.querySelector(".rd"))),
    bar: m ? [...m.querySelectorAll(".bar i")].map(i => i.style.width) : [], aria: m && m.querySelector(".bar").getAttribute("aria-label") };
  return { halves, head, lead: norm(txt(document.querySelector(".lead"))), legend: norm(txt(document.querySelector(".legend"))),
    games: [...document.querySelectorAll(".game")].map(b => [b.dataset.pk, norm(b.textContent), b.getAttribute("aria-pressed")]) };
}"""
CARD = """() => {
  const c = document.querySelector("#card"); if (!c) return null;
  const norm = s => (s == null ? null : s.replace(/\\s+/g, " ").trim()), t = s => { const n = c.querySelector(s); return n ? norm(n.textContent) : null; };
  const chips = s => [...c.querySelectorAll(s)].map(n => [n.dataset.chip, norm(n.textContent), n.lang]);
  return { idle: c.classList.contains("idle"), name: t("h2"), tagline: [...c.querySelectorAll(".tagline > *")].map(n => n.textContent), ko: t(".ko"), base: t(".base"), freq: t(".freq"),
    bars: [...c.querySelectorAll(".barx")].map(b => [b.querySelector("span").textContent, b.querySelector("b").textContent, b.querySelector("i").style.width]),
    nu: [...c.querySelectorAll(".nu")].map(n => n.textContent), flat: !!c.querySelector(".cross.flat"), cw: t(".cw"),
    up: chips(".cross .up .chip"), lf: chips(".cross .lf .chip"), rt: chips(".cross .rt .chip"), dn: chips(".cross .dn .chip"), xs: chips(".chips .chip"),
    marks: [...c.querySelectorAll(".marks button")].map(b => [b.textContent, b.classList.contains("ghost")]), nb: t("h3.nb"), empties: [...c.querySelectorAll(".empty")].map(n => norm(n.textContent)) };
}"""
GLS = "key => [...document.querySelectorAll('.gls')].filter(n => n.dataset.g === key).flatMap(n => [...n.querySelectorAll('.ge')].map(e => [e.tagName, e.textContent]))"
GLS_ALL = "() => [...document.querySelectorAll('.gls')].map(n => [n.dataset.g, [...n.querySelectorAll('.ge')].map(e => e.textContent)]).filter(x => x[1].length)"
TABS_N = "[...document.querySelectorAll('#tabs .tab')].map(t => [[...t.childNodes].filter(c => c.nodeName !== 'SMALL').map(c => c.textContent).join(''), t.getAttribute('aria-selected')])"
TABS_O = "[...document.querySelectorAll('#tabs .tab')].map(t => [t.textContent, t.getAttribute('aria-selected')])"
MINI = "(document.querySelector('#mini') || {}).textContent || ''"
TABS = [("예습", "prep"), ("문제", "quiz"), ("기사", "recap"), ("맞대결", "rel")]
PORTED = {"recap": ".recap", "prep": ".prep", "quiz": ".quiz"}   # 옮긴 화면과 그 화면의 뿌리. 화면을 옮길 때마다 여기에 더한다
TODO = [t for t in TABS if t[1] not in PORTED]
store = lambda side, key: {k: v for k, v in side.js(f"JSON.parse(localStorage.getItem('{key}'))").items() if k != "lang"}   # 공부 기록. lang은 여는 방법이 달라서 뺀다

def diff(a, b, path="", out=None, limit=40):
    """다른 자리의 경로만 모은다. 문장(.text)은 길이만, 나머지는 짧은 값만 보여 준다."""
    out = [] if out is None else out
    if len(out) >= limit: return out
    if type(a) != type(b): out.append((path, "type", type(a).__name__, type(b).__name__))
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b: out.append((path + "." + k, "missing", k in a, k in b))
            else: diff(a[k], b[k], path + "." + k, out, limit)
    elif isinstance(a, list):
        if len(a) != len(b): out.append((path, "len", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)): diff(x, y, f"{path}[{i}]", out, limit)
    elif a != b:
        short = lambda v: v if not isinstance(v, str) or (len(v) <= 28 and not path.endswith(".text")) else f"<{len(v)}자>"
        out.append((path, "value", short(a), short(b)))
    return out

class Side:
    def __init__(self, run, url, kind, viewport=(1280, 900), block=False, route=None, init=None, **opts):
        self.kind, self.run = kind, run
        self.ctx = run.browser.new_context(viewport={"width": viewport[0], "height": viewport[1]}, locale="ko-KR", **opts)
        run.ctxs.append(self.ctx)
        if init: self.ctx.add_init_script(init)   # 페이지의 스크립트보다 먼저 돈다. 공부 기록을 미리 넣어 둘 때 쓴다
        self.errors, self.reqs = [], []
        if route: self.ctx.route("https://statsapi.mlb.com/**", route)
        elif block: self.ctx.route("https://statsapi.mlb.com/**", lambda route: route.abort())
        else: self.ctx.route("https://statsapi.mlb.com/**", run.env.handle)
        self.page = self.ctx.new_page()
        self.page.on("console", lambda m: self.errors.append("console: " + m.text[:200]) if m.type == "error" else None)
        self.page.on("pageerror", lambda e: self.errors.append("pageerror: " + str(e)[:300]))
        self.page.on("request", lambda r: self.reqs.append(r.url.replace("https://statsapi.mlb.com/api", "")) if "statsapi.mlb.com" in r.url else None)
        run.errs[kind] = self.errors
        self.page.goto(url, wait_until="domcontentloaded")
    def ready(self):
        self.page.wait_for_selector(".half", timeout=WAIT, state="attached"); time.sleep(0.8)
    def ex(self): return self.page.evaluate(EXTRACT)
    def halves(self): return self.ex()["halves"]
    def head(self): return self.ex()["head"]
    def card(self): return self.page.evaluate(CARD)
    def gls(self, key): return self.page.evaluate(GLS, key)
    def js(self, code, arg=None): return self.page.evaluate(code, arg) if arg is not None else self.page.evaluate(code)
    def click(self, sel, settle=1.2):
        loc = self.page.locator(sel).first
        loc.scroll_into_view_if_needed(); loc.click(); time.sleep(settle)
    def skey(self, sel): return self.page.locator(sel).first.evaluate("el => el.closest('[data-s]').dataset.s")
    def shot(self, name, full=False):
        out = self.run.env.OUT   # 그림은 --shots를 줬을 때만 남긴다
        if out: out.mkdir(parents=True, exist_ok=True); self.page.screenshot(path=str(out / (name + ".png")), full_page=full)
    def close(self):
        self.ctx.close(); self.run.ctxs.remove(self.ctx)

class Run:
    def __init__(self, browser, env): self.browser, self.env, self.results, self.ctxs, self.errs = browser, env, [], [], {}
    def side(self, url, kind, **kw): return Side(self, url, kind, **kw)
    def check(self, name, a, b):
        d = diff(a, b); self.results.append((name, not d))
        print(("  같음  " if not d else "  다름  ") + name)
        for row in d[:12]: print("         ", row)
        return not d
    def ok(self, name, cond, note=""):
        self.results.append((name, bool(cond))); print(("  맞음  " if cond else "  틀림  ") + name + (("  | " + str(note)) if note != "" else ""))
        return bool(cond)
    def close_all(self):
        for c in list(self.ctxs):
            try: c.close()
            except Exception: pass
        self.ctxs.clear()

TARGETS = [("3회말 lays out", '#h-3B .u[data-id="en:lay out|V"]', "3B"), ("4회말 캡션의 fans", '#h-4B .capb .u[data-id="en:fan|V"]', "4B"), ("9회말 laces", '#h-9B .u[data-id="en:lace|V"]', "9B")]

def en(R):
    env = R.env
    cold = not env.cache
    n = R.side(env.NEW + "#/read", "새 화면(영어)")
    if cold: time.sleep(0.35); n.shot("read-0-skeleton")
    n.ready()
    o = R.side(env.OLD + "?lang=en&tab=read", "예전 화면(영어)"); o.ready()
    R.check("부르는 주소와 횟수 (새 화면 = 예전 화면)", sorted(n.reqs), sorted(o.reqs))
    print("    새 화면이 부른 주소:", len(n.reqs), "개 /", " ".join(u.split("?")[0] for u in n.reqs))
    a, b = n.ex(), o.ex()
    print("    반 이닝", len(a["halves"]), "타석", sum(len(h["pas"]) for h in a["halves"]), "문장", sum(len(pa["sents"]) for h in a["halves"] for pa in h["pas"]),
          "표현", sum(len(s["units"]) for h in a["halves"] for pa in h["pas"] for s in pa["sents"]))
    R.check("경기 목록", a["games"], b["games"])
    R.check("머리: 제목, 날짜, 점수판, 막대, 숫자", a["head"], b["head"])
    R.check("안내 글과 범례", [a["lead"], a["legend"]], [b["lead"], b["legend"]])
    R.check("전 타석: 문장, 표현의 자리와 열쇠와 표시", [h["pas"] for h in a["halves"]], [h["pas"] for h in b["halves"]])
    R.check("회 머리와 회 끝", [[h["key"], h["head"], h["hend"]] for h in a["halves"]], [[h["key"], h["head"], h["hend"]] for h in b["halves"]])
    R.check("고른 말이 없을 때의 카드", n.card(), o.card())
    R.check("탭의 이름과 차례, 고른 탭", n.js(TABS_N), o.js(TABS_O))
    n.shot("read-1-top")
    for i, (name, sel, hk) in enumerate(TARGETS):
        cn, co = n.page.locator(sel).count(), o.page.locator(sel).count()
        if not R.ok(f"{name}: 두 화면의 그 자리에 있다", cn == 1 and co == 1, f"새 화면 {cn}곳, 예전 화면 {co}곳"): continue
        kn, ko = n.skey(sel), o.skey(sel)
        R.check(name + ": 문장의 열쇠", kn, ko)
        n.click(sel, 0.12); n.shot(f"read-{i + 2}a-moving")   # 움직이는 중간
        time.sleep(1.5); o.click(sel, 0.6)
        n.shot(f"read-{i + 2}b-card")
        R.check(name + ": 문장 아래의 뜻풀이 줄", n.gls(kn), o.gls(ko))
        R.check(name + ": 카드", n.card(), o.card())
        R.check(name + ": 누른 뒤의 머리", n.head(), o.head())
        R.check(name + ": 누른 뒤 전 타석의 표시", n.halves(), o.halves())
        R.check(name + ": 탭 오른쪽의 작은 진도", n.js(MINI), o.js(MINI))
    n.click('#card .cross .up .chip', 1.5); o.click('#card .cross .up .chip', 0.5)
    R.check("카드 안의 다른 말을 누르면 그 말의 카드", n.card(), o.card()); n.shot("read-5-chip")
    n.click('#h-1T [data-ans]', 0.4); o.click('#h-1T [data-ans]', 0.4)
    for hk in ["1T", "3B"]:
        n.click(f'[data-done="{hk}"]', 1.0); o.click(f'[data-done="{hk}"]', 0.5)
        ea, eb = n.ex(), o.ex()
        R.check(f"{hk} 다 읽은 뒤: 그 회의 표시와 회 끝", [h for h in ea["halves"] if h["key"] == hk], [h for h in eb["halves"] if h["key"] == hk])
        R.check(f"{hk} 다 읽은 뒤: 머리", ea["head"], eb["head"])
        d = diff([h["pas"] for h in ea["halves"] if h["key"] != hk], [h["pas"] for h in eb["halves"] if h["key"] != hk], limit=10 ** 6)
        print(f"    (알림) {hk}를 다 읽은 직후 다른 회의 표시가 다른 곳 {len(d)}곳:", sorted(set((r[2], r[3]) for r in d)), "(새 화면, 예전 화면)")
    n.shot("read-6-done")
    n.js("document.querySelector('#h-3B .hend').scrollIntoView({block:'center'})"); time.sleep(0.3); n.shot("read-7-review")
    for label in ["뜻 보기", "떠올렸어요"]:
        n.click(f'#h-3B .rev button:has-text("{label}")', 0.8); o.click(f'#h-3B .rev button:has-text("{label}")', 0.5)
        ea, eb = n.ex(), o.ex()
        R.check(f"복습에서 {label}: 그 회와 머리", [[h for h in ea["halves"] if h["key"] == "3B"], ea["head"]], [[h for h in eb["halves"] if h["key"] == "3B"], eb["head"]])
    n.click('#h-9B .u[data-id="en:lace|V"]', 1.2); o.click('#h-9B .u[data-id="en:lace|V"]', 0.5)
    n.click('#card [data-mark="known"]', 0.9); o.click('#card [data-mark="known"]', 0.5)
    R.check("카드에서 아는 말로: 카드와 머리", [n.card(), n.head()], [o.card(), o.head()])
    n.click('#card [data-mark="study"]', 0.9); o.click('#card [data-mark="study"]', 0.5)
    R.check("카드에서 공부할 말로: 카드와 머리", [n.card(), n.head()], [o.card(), o.head()])
    n.click('#card .close', 0.5); o.click('#card .close', 0.4)
    R.check("카드를 닫으면 공부할 말 목록", n.card(), o.card())
    st_n = n.js("JSON.parse(localStorage.getItem('pbw3'))"); st_o = o.js("JSON.parse(localStorage.getItem('pbw2'))")
    R.check("localStorage의 공부 기록 (새 pbw3 = 예전 pbw2, lang은 빼고)", {k: v for k, v in st_n.items() if k != "lang"}, {k: v for k, v in st_o.items() if k != "lang"})
    print("    새 화면의 localStorage 열쇠:", n.js("Object.keys(localStorage)"), "| 기록의 칸:", sorted(st_n), "| lang:", repr(st_n.get("lang")), repr(st_o.get("lang")), "| 글자 수", len(json.dumps(st_n)))
    # 탭과 남은 화면의 자리
    R.check("탭 오른쪽의 작은 진도", n.js(MINI), o.js(MINI))
    print("    새 화면의 탭:", n.js("[...document.querySelectorAll('#tabs .tab')].map(t => t.textContent)"), "|", n.js(MINI))
    n.js("window.scrollTo(0, 0)"); time.sleep(0.3); n.shot("tabs-read")
    box = n.js("(() => { const t = document.querySelector('#tabs'), c = document.querySelector('#card').getBoundingClientRect(), m = document.querySelector('#mini').getBoundingClientRect(); return [t.scrollWidth, t.clientWidth, Math.round(m.right), Math.round(c.left)]; })()")
    R.ok("탭 줄이 넘치지 않고 카드와 겹치지 않는다", box[0] <= box[1] and box[2] <= box[3], box)
    before = len(n.reqs)
    n.page.goto(env.NEW + "#/"); time.sleep(0.6); n.page.goto(env.NEW + "#/read"); time.sleep(0.8)
    R.ok("첫 화면에 다녀와도 API를 다시 부르지 않는다", len(n.reqs) == before, f"{before} → {len(n.reqs)}")
    for name, rid in TABS:
        n.click(f'#tabs .tab:has-text("{name}")', 0.7)
        sel_tab = n.js("[...document.querySelectorAll('#tabs .tab[aria-selected=true]')].map(t => t.textContent)")
        here = n.js("location.hash") == "#/" + rid and len(sel_tab) == 1 and name in sel_tab[0]
        if rid in PORTED:   # 옮긴 화면: 안내 카드가 아니라 그 화면이 뜨고, 탭에 "옮기는 중" 딱지가 없다
            R.ok(f"{name}: 탭과 옮긴 화면", here and n.page.locator(PORTED[rid]).count() == 1 and n.page.locator(".soon").count() == 0 and "옮기는 중" not in sel_tab[0], "mini: " + n.js(MINI))
            n.shot("tab-" + rid); continue
        txt = n.page.locator(".soon").inner_text().replace("\n", " | ")
        R.ok(f"{name}: 탭과 안내 카드", "옮기는 중입니다. 지금은 읽기 화면에서 이 경기를 읽을 수 있습니다." in txt and "web/index.html" not in txt and here, "mini: " + n.js(MINI))
        n.shot("soon-" + rid)
    n.click('#tabs .tab:has-text("읽기")', 0.9)
    o.click('#tabs [data-tab="quiz"]', 0.5); o.click('#tabs [data-tab="read"]', 0.6)   # 예전 화면도 탭을 다녀와서 전부 다시 그리게 한다
    R.check("탭에 다녀온 뒤의 전 타석 (두 화면 모두 다시 그린 뒤)", n.halves(), o.halves())
    R.check("탭에 다녀온 뒤의 뜻풀이 줄 전부", n.js(GLS_ALL), o.js(GLS_ALL))
    R.check("탭에 다녀온 뒤의 머리", n.head(), o.head())
    R.ok("탭을 오가도 API를 다시 부르지 않는다", len(n.reqs) == before, f"{before} → {len(n.reqs)}")
    n.close(); o.close()

def other(R, label, qn, qo):
    env = R.env
    n = R.side(env.NEW + qn, f"새 화면({label})"); n.ready()
    o = R.side(env.OLD + qo, f"예전 화면({label})"); o.ready()
    a, b = n.ex(), o.ex()
    R.check(f"[{label}] 부르는 주소와 횟수", sorted(n.reqs), sorted(o.reqs))
    R.check(f"[{label}] 머리", a["head"], b["head"])
    R.check(f"[{label}] 안내 글", a["lead"], b["lead"])
    R.check(f"[{label}] 전 타석: 문장, 표현, 기초 낱말", [h["pas"] for h in a["halves"]], [h["pas"] for h in b["halves"]])
    print("    표현", sum(len(s["units"]) for h in a["halves"] for pa in h["pas"] for s in pa["sents"]), "기초 낱말", sum(len(s["basics"]) for h in a["halves"] for pa in h["pas"] for s in pa["sents"]))
    if label == "스페인어":
        sel = ".half .b"; k = n.skey(sel); n.click(sel, 0.5); o.click(sel, 0.4)
        R.check(f"[{label}] 기초 낱말을 누르면 뜻풀이 줄", n.gls(k), o.gls(k))
        idx = n.js("[...document.querySelectorAll('.half .u')].findIndex(u => /\\|V$/.test(u.dataset.id))")
        sel = f".half .u >> nth={idx}"
    else:
        sel = '#h-4B .capb .u[data-id="en:fan|V"]'
    k = n.skey(sel); n.click(sel, 1.5); o.click(sel, 0.5)
    R.check(f"[{label}] 표현을 누르면 뜻풀이 줄", n.gls(k), o.gls(k))
    R.check(f"[{label}] 카드", n.card(), o.card())
    R.check(f"[{label}] 누른 뒤 전 타석의 표시", n.halves(), o.halves())
    n.shot("read-8-es" if label == "스페인어" else "read-9-both")
    if label != "스페인어":
        sel = '#card .chips .chip'; n.click(sel, 1.5); o.click(sel, 0.5)
        R.check(f"[{label}] 다른 언어의 말을 누르면 그 말의 카드", n.card(), o.card())
    n.close(); o.close()

def es(R): other(R, "스페인어", "?lang=es#/read", "?lang=es&tab=read")
def both(R): other(R, "두 언어 같이 보기", "?lang=en&both=1#/read", "?lang=en&both=1&tab=read")

def fail(R):
    env = R.env
    n = R.side(env.NEW + "#/read", "새 화면(API 막음)", block=True)
    n.page.wait_for_selector(".err", timeout=8000); time.sleep(0.3)
    msg = n.page.locator(".err").inner_text().replace("\n", " | ")
    R.ok("API가 실패하면 인터넷 연결을 확인해 달라고 안내한다", "인터넷 연결을 확인해 주세요" in msg, msg)
    n.shot("read-err"); n.close()
    if TODO:   # 아직 옮기지 않은 화면을 바로 열면 안내 카드만 뜨고 API를 부르지 않는다
        name, rid = next((t for t in TODO if t[1] == "quiz"), TODO[0])
        n = R.side(env.NEW + "?tab=" + rid, f"새 화면({name}을 바로 열기)", block=True)
        n.page.wait_for_selector(".soon", timeout=8000); time.sleep(0.6)
        R.ok(f"?tab={rid}로 바로 열면 {name}의 안내 카드가 뜨고 API를 부르지 않는다", not n.reqs and n.js("location.hash") == "#/" + rid and n.page.locator("#mini").count() == 0, f"부른 횟수 {len(n.reqs)}")
        n.shot("soon-direct"); n.close()
    else:   # 다 옮긴 뒤: 바로 열어도 그 화면이 뜬다
        n = R.side(env.NEW + "?tab=quiz", "새 화면(문제를 바로 열기)"); n.page.wait_for_selector(PORTED["quiz"], timeout=WAIT); time.sleep(0.6)
        R.ok("?tab=quiz로 바로 열면 문제 화면이 뜬다", n.js("location.hash") == "#/quiz" and n.page.locator(".soon").count() == 0, f"부른 횟수 {len(n.reqs)}"); n.close()
    n = R.side(env.NEW, "새 화면(첫 화면)", block=True); time.sleep(1.2)
    R.ok("첫 화면은 API를 부르지 않는다", not n.reqs, f"부른 횟수 {len(n.reqs)}"); n.close()

SHEET = "(() => { const c = document.querySelector('#card'); return [c.classList.contains('show'), getComputedStyle(c).display !== 'none', c.classList.contains('idle')]; })()"
OVER = "[document.documentElement.scrollWidth, window.innerWidth]"

def narrow(R):
    """좁은 화면(390x844). 표현을 누르면 뜻풀이 줄이 먼저 나오고, 그 줄의 말을 눌러야 카드가 아래에서 올라온다 (예전 화면과 같은 규칙)"""
    env = R.env; vp = dict(viewport=(390, 844), device_scale_factor=2)
    h = R.side(env.NEW, "새 화면(좁은 첫 화면)", block=True, **vp); time.sleep(1.6)
    w = h.js(OVER); R.ok("좁은 첫 화면: 옆으로 넘치지 않는다", w[0] <= w[1], w)
    h.shot("narrow-home-1")
    total = h.js("document.body.scrollHeight")
    for y in range(500, total, 500): h.js(f"window.scrollTo(0, {y})"); time.sleep(0.55)   # 천천히 내려가며 아래 구역이 올라오게 한다
    h.js("window.scrollTo(0, 0)"); time.sleep(0.3); h.shot("narrow-home-full", full=True)
    hidden = h.js("[...document.querySelectorAll('main section, main .sec')].filter(e => getComputedStyle(e).opacity !== '1').length")
    R.ok("좁은 첫 화면: 끝까지 내리면 모든 구역이 보인다", hidden == 0, hidden)
    h.click(".flip >> nth=0", 0.9); h.shot("narrow-home-flip"); h.close()
    n = R.side(env.NEW + "#/read", "새 화면(좁은 읽기)", **vp); n.ready()
    o = R.side(env.OLD + "?lang=en&tab=read", "예전 화면(좁은 읽기)", **vp); o.ready()
    w = n.js(OVER); R.ok("좁은 읽기 화면: 옆으로 넘치지 않는다", w[0] <= w[1], w)
    n.shot("narrow-read-1")
    R.check("좁은 화면: 전 타석", n.halves(), o.halves())
    R.check("좁은 화면: 처음에는 카드가 보이지 않는다", n.js(SHEET), o.js(SHEET))
    sel = TARGETS[0][1]; k = n.skey(sel)
    n.click(sel, 1.0); o.click(sel, 0.5)
    R.check("좁은 화면: 표현을 누르면 뜻풀이 줄", n.gls(k), o.gls(k))
    R.check("좁은 화면: 표현을 눌러도 카드는 아직 올라오지 않는다", n.js(SHEET), o.js(SHEET))
    n.shot("narrow-read-2-gloss")
    g = f'.gls[data-g="{k}"] .ge'
    n.click(g, 0.15); n.shot("narrow-read-3a-rising"); time.sleep(1.2); o.click(g, 0.5)
    R.check("좁은 화면: 뜻풀이 줄의 말을 누르면 카드가 올라온다", n.js(SHEET), o.js(SHEET))
    R.check("좁은 화면: 카드", n.card(), o.card())
    n.shot("narrow-read-3b-sheet")
    box = n.js("(() => { const r = document.querySelector('#card').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom), innerWidth, innerHeight]; })()")
    R.ok("좁은 화면: 카드는 화면 아래에 붙고 화면을 넘지 않는다", box[0] == 0 and box[1] == box[4] and box[3] == box[5] and box[2] >= 0, box)
    n.click('#card .cross .up .chip', 1.2); o.click('#card .cross .up .chip', 0.5)
    R.check("좁은 화면: 카드 안의 다른 말", [n.card(), n.js(SHEET)], [o.card(), o.js(SHEET)])
    n.click('#card .close', 0.5); o.click('#card [data-close]', 0.4)
    R.check("좁은 화면: 닫으면 카드가 내려간다", n.js(SHEET), o.js(SHEET))
    n.click('[data-done="3B"]', 0.8); o.click('[data-done="3B"]', 0.5)
    n.js("document.querySelector('#h-3B .hend').scrollIntoView({block:'center'})"); time.sleep(0.3); n.shot("narrow-read-4-review")
    n.js("document.querySelector('#h-4B').scrollIntoView({block:'start'})"); time.sleep(0.4); n.shot("narrow-read-5-sticky")
    w = n.js(OVER); R.ok("좁은 읽기 화면: 누른 뒤에도 옆으로 넘치지 않는다", w[0] <= w[1], w)
    if TODO:
        n.click(f'#tabs .tab:has-text("{next((t for t in TODO if t[1] == "quiz"), TODO[0])[0]}")', 0.7); n.shot("narrow-soon"); w = n.js(OVER); R.ok("좁은 안내 화면: 옆으로 넘치지 않는다", w[0] <= w[1], w)
    else: R.ok("좁은 화면: 옮기는 중인 탭이 남아 있지 않다", n.page.locator("#tabs .tab.todo").count() == 0)
    n.close(); o.close()
    b = R.side(env.NEW + "?lang=es&both=1#/read", "새 화면(좁은 스페인어, 두 언어)", **vp); b.ready()
    w = b.js(OVER); R.ok("좁은 화면(스페인어, 두 언어): 옆으로 넘치지 않는다", w[0] <= w[1], w); b.shot("narrow-read-6-es"); b.close()

def mid(R):
    """중간 너비(1024x720, 낮은 화면). 탭 줄이 넘치지 않고 카드와 겹치지 않아야 한다"""
    env = R.env
    for wv, hv in [(1024, 720), (920, 700), (1440, 800)]:
        n = R.side(env.NEW + "#/read", f"새 화면({wv}x{hv})", viewport=(wv, hv)); n.ready()
        w = n.js(OVER); R.ok(f"{wv}x{hv}: 옆으로 넘치지 않는다", w[0] <= w[1], w)
        n.click(TARGETS[2][1], 1.6)
        box = n.js("(() => { const t = document.querySelector('#tabs'), c = document.querySelector('#card').getBoundingClientRect(), last = [...t.children].filter(e => getComputedStyle(e).display !== 'none').pop().getBoundingClientRect(); return [t.scrollWidth, t.clientWidth, Math.round(last.right), Math.round(c.left), Math.round(c.top), Math.round(c.bottom), innerHeight, document.querySelector('#card').scrollHeight]; })()")
        R.ok(f"{wv}x{hv}: 탭 줄이 넘치지 않고 카드와 겹치지 않는다", box[0] <= box[1] and box[2] <= box[3], box)
        R.ok(f"{wv}x{hv}: 카드가 화면 안에 있다", box[4] >= 0 and box[5] <= box[6], f"카드 위 {box[4]}, 아래 {box[5]}, 화면 높이 {box[6]}, 카드 속 내용 높이 {box[7]}")
        n.shot(f"mid-{wv}"); n.close()

ACT = """() => { const a = document.activeElement, all = [...document.querySelectorAll('.col .u, .col .b')], sents = [...document.querySelectorAll('.col [data-s]')].filter(s => s.querySelector('.u,.b'));
  const s = a && a.closest ? a.closest('[data-s]') : null, r = a && a.getBoundingClientRect ? a.getBoundingClientRect() : null;
  return { tag: a ? a.tagName : null, unit: !!(a && a.matches && a.matches('.u,.b')), i: all.indexOf(a), id: a && a.dataset ? (a.dataset.id || a.dataset.chip || null) : null, cls: a && a.className ? String(a.className) : '',
    sent: sents.indexOf(s), firstInSent: !!(s && s.querySelector('.u,.b') === a), inCard: !!(a && a.closest && a.closest('#card')), text: a && a.tagName === 'BUTTON' ? a.textContent : null,
    top: r ? Math.round(r.top) : null, bottom: r ? Math.round(r.bottom) : null, vh: innerHeight, ring: a ? getComputedStyle(a).outlineStyle : null, y: Math.round(scrollY) }; }"""

def keys(R):
    """키보드로 낱말 고르기. 화살표로 옮기고, Enter나 스페이스로 고르고, Tab으로 카드에 드나들고, Esc로 닫는다"""
    env = R.env
    n = R.side(env.NEW + "#/read", "새 화면(키보드)"); n.ready()
    o = R.side(env.OLD + "?lang=en&tab=read", "예전 화면(키보드)"); o.ready()
    kb = n.page.keyboard; act = lambda: n.js(ACT)
    a0 = act(); R.ok("처음에는 초점이 아무 말에도 없다", not a0["unit"], a0["tag"])
    y0 = a0["y"]; kb.press("ArrowDown"); time.sleep(0.4); a = act()
    R.ok("초점이 없을 때 아래 화살표는 화면을 굴린다 (가로채지 않는다)", not a["unit"] and a["y"] > y0, f"{y0} → {a['y']}")
    kb.press("ArrowUp"); time.sleep(0.3)
    n.js("document.querySelector('#h-1T').scrollIntoView({block:'start'})"); time.sleep(0.3)
    kb.press("ArrowRight"); time.sleep(0.2); a1 = act()
    R.ok("초점이 없을 때 오른쪽 화살표를 누르면 화면에 보이는 첫 말에서 시작한다", a1["unit"] and a1["top"] >= 60 and a1["bottom"] <= a1["vh"] and a1["ring"] != "none", {k: a1[k] for k in ("i", "id", "top", "ring")})
    n.shot("keys-1-focus")
    seq = [a1["i"]]
    for _ in range(3): kb.press("ArrowRight"); time.sleep(0.08); seq.append(act()["i"])
    kb.press("ArrowLeft"); time.sleep(0.08); seq.append(act()["i"])
    R.ok("좌우 화살표는 앞뒤의 말로 옮긴다", seq == [a1["i"], a1["i"] + 1, a1["i"] + 2, a1["i"] + 3, a1["i"] + 2], seq)
    s0 = act()["sent"]; moves = []
    for k in ["ArrowDown", "ArrowDown", "ArrowUp"]:
        kb.press(k); time.sleep(0.1); a = act(); moves.append((a["sent"], a["firstInSent"]))
    R.ok("위아래 화살표는 앞뒤 문장의 첫 말로 옮긴다", moves == [(s0 + 1, True), (s0 + 2, True), (s0 + 1, True)], [s0, moves])
    st0 = n.js("localStorage.getItem('pbw3')"); R.ok("옮기는 것만으로는 공부 기록이 바뀌지 않는다", n.card()["idle"] and (st0 is None or '"study":{"en":[]' in st0), st0 and st0[:60])
    for _ in range(40): kb.press("ArrowDown"); time.sleep(0.03)
    time.sleep(0.4); a = act()
    R.ok("멀리 옮겨도 초점이 탭 줄 아래 화면 안에 있다", a["unit"] and a["top"] >= 50 and a["bottom"] <= a["vh"], {k: a[k] for k in ("sent", "top", "bottom", "vh")})
    # 고르기: 3회말 lays out에 초점을 두고 Enter. 예전 화면도 초점을 두고 Enter를 받는다
    sel = TARGETS[0][1]
    for side in (n, o): side.page.locator(sel).first.focus(); side.page.keyboard.press("Enter")
    time.sleep(1.6)
    R.check("Enter로 고르면 카드", n.card(), o.card())
    R.check("Enter로 고른 뒤 전 타석의 표시", n.halves(), o.halves())
    R.check("Enter로 고른 뒤 머리", n.head(), o.head())
    a = act(); R.ok("고른 뒤에도 초점은 그 말에 있다", a["unit"] and a["id"] == "en:lay out|V" and "sel" in a["cls"], a["cls"])
    n.shot("keys-2-enter")
    kb.press("Tab"); time.sleep(0.15); a = act(); R.ok("고른 말에서 Tab을 누르면 카드 안으로 들어간다", a["inCard"] and a["text"] == "닫기", a["text"])
    kb.press("Tab"); time.sleep(0.15); a = act(); first_chip = a["id"]; R.ok("카드 안에서 Tab은 다음 단추로 간다", a["inCard"] and a["id"] is not None, a["id"])
    n.shot("keys-3-card")
    kb.press("Shift+Tab"); kb.press("Shift+Tab"); time.sleep(0.15); a = act()
    R.ok("카드의 첫 단추에서 Shift+Tab을 누르면 읽던 말로 돌아온다", a["unit"] and a["id"] == "en:lay out|V", a["id"])
    kb.press("Tab"); nb = n.js("document.querySelectorAll('#card button').length")
    for _ in range(nb - 1): kb.press("Tab")
    time.sleep(0.1); a = act(); R.ok("Tab을 거듭 누르면 카드의 마지막 단추까지 간다", a["inCard"] and a["text"] == "공부할 말로", a["text"])
    kb.press("Tab"); time.sleep(0.15); a = act(); R.ok("카드의 마지막 단추에서 Tab을 누르면 읽던 말로 돌아온다", a["unit"] and a["id"] == "en:lay out|V", a["id"])
    kb.press("Tab"); kb.press("Tab"); time.sleep(0.1); kb.press("Enter"); time.sleep(1.4); a = act()
    o.click(f'#card [data-chip="{first_chip}"]', 0.5)
    R.check("카드 안의 다른 말을 Enter로 고르면 그 말의 카드", n.card(), o.card())
    R.ok("새 카드로 초점이 따라간다", a["inCard"] and a["text"] == "닫기", a["text"])
    kb.press("Escape"); time.sleep(0.5); a = act()
    o.click('#card [data-close]', 0.4)
    R.check("Esc로 닫으면 공부할 말 목록", n.card(), o.card())
    R.ok("Esc로 닫으면 초점이 읽던 말로 돌아온다", a["unit"] and a["id"] == "en:lay out|V", a["id"])
    # 스페이스로 고르기: 화면이 굴러가지 않아야 한다
    sel2 = TARGETS[1][1]
    for side in (n, o): side.page.locator(sel2).first.focus()
    time.sleep(0.3); y1 = act()["y"]
    for side in (n, o): side.page.keyboard.press("Space")
    time.sleep(1.4); a = act()
    R.check("스페이스로 고르면 카드", n.card(), o.card())
    R.ok("스페이스로 골라도 화면이 굴러가지 않는다", a["y"] == y1, f"{y1} → {a['y']}")
    kb.press("Tab"); time.sleep(0.1); kb.press("Enter"); time.sleep(0.5); a = act()   # 닫기 단추를 Enter로
    R.ok("닫기 단추를 Enter로 누르면 카드가 닫히고 초점이 읽던 말로 돌아온다", n.card()["idle"] and a["unit"] and a["id"] == "en:fan|V", a["id"])
    o.click('#card [data-close]', 0.4)
    R.check("키보드로 한 뒤의 전 타석", n.halves(), o.halves())
    R.check("키보드로 한 뒤의 공부 기록", {k: v for k, v in n.js("JSON.parse(localStorage.getItem('pbw3'))").items() if k != "lang"}, {k: v for k, v in o.js("JSON.parse(localStorage.getItem('pbw2'))").items() if k != "lang"})
    # 다른 곳의 화살표는 건드리지 않는다
    n.page.locator("#date").focus(); kb.press("ArrowRight"); time.sleep(0.1); a = act()
    R.ok("날짜 칸에서의 화살표는 가로채지 않는다", a["tag"] == "INPUT", a["tag"])
    R.ok("키보드 안내 글이 보인다", n.page.locator(".keys").is_visible(), n.page.locator(".keys").inner_text())
    n.close(); o.close()

HOME0 = """() => { const op = e => +getComputedStyle(e).opacity;
  return { hero: [...document.querySelectorAll('.hero > *')].map(op), four: [...document.querySelectorAll('.four > li')].map(op), secs: [...document.querySelectorAll('main > section')].map(op) }; }"""
FLIP = """async () => { document.querySelector('.flip').click(); await new Promise(r => setTimeout(r, 70));
  return Math.round(new DOMMatrix(getComputedStyle(document.querySelector('.flip-in')).transform).m11 * 100) / 100; }"""
PRESS = """async sel => { document.querySelector(sel).click(); await new Promise(r => setTimeout(r, 90));
  const c = document.querySelector('#card .card-in'), cs = getComputedStyle(c), bar = document.querySelector('#card .barx i'), w = e => e.getBoundingClientRect().width;
  return { card: +cs.opacity, shift: cs.transform, bar: Math.round(100 * w(bar) / w(bar.parentElement)), chips: [...document.querySelectorAll('#card .cross .chip')].map(x => +getComputedStyle(x).opacity),
    running: document.getAnimations().length, meter: Math.round(w(document.querySelector('.meter .bar i.s')) * 10) / 10, gloss: [...document.querySelectorAll('.gls .ge')].map(x => +getComputedStyle(x).opacity),
    pop: [...document.querySelectorAll('.num.pop')].map(x => getComputedStyle(x).animationName) }; }"""
JUMP = """async key => { document.querySelector('[data-jump="' + key + '"]').click(); await new Promise(r => setTimeout(r, 90)); return Math.round(document.querySelector('#h-' + key).getBoundingClientRect().top); }"""
SHIM = "(() => { const d = document.createElement('div'); d.className = 'sk'; document.body.appendChild(d); const v = getComputedStyle(d).animationName; d.remove(); return v; })()"

def motion(R):
    """움직임을 줄이라는 설정(prefers-reduced-motion). 켠 쪽은 누른 지 0.1초 안에 끝 모습이어야 하고, 끈 쪽은 그때 아직 움직이는 중이어야 한다"""
    env = R.env; got = {}
    for label, opts in [("줄임", dict(reduced_motion="reduce")), ("보통", dict(reduced_motion="no-preference"))]:
        h = R.side(env.NEW, f"새 화면(첫 화면, 움직임 {label})", block=True, **opts)
        h.page.wait_for_selector(".four > li", state="attached"); h0 = h.js(HOME0); time.sleep(0.25); h1 = h.js(HOME0)
        if label == "줄임": h.shot("motion-reduced-home")
        flip = h.js(FLIP); h.close()
        n = R.side(env.NEW + "#/read", f"새 화면(읽기, 움직임 {label})", **opts); n.ready()
        shim = n.js(SHIM); press = n.js(PRESS, TARGETS[0][1])
        if label == "줄임": n.shot("motion-reduced-card")
        time.sleep(1.6); after = n.js("(() => { const bar = document.querySelector('#card .barx i'), w = e => e.getBoundingClientRect().width; return [Math.round(100 * w(bar) / w(bar.parentElement)), Math.round(w(document.querySelector('.meter .bar i.s')) * 10) / 10]; })()")
        card = n.card(); halves = n.halves()
        n.js("window.scrollTo(0, 0)"); time.sleep(0.4); jump = n.js(JUMP, "9T")
        got[label] = dict(h0=h0, h1=h1, flip=flip, shim=shim, press=press, after=after, card=card, halves=halves, jump=jump); n.close()
    r, d = got["줄임"], got["보통"]
    R.ok("줄임: 첫 화면이 처음부터 다 보인다 (제목, 카드 넷, 아래 구역)", all(v == 1 for k in ("hero", "four", "secs") for v in r["h0"][k]), r["h0"])
    R.ok("보통: 첫 화면은 차례로 떠오른다 (처음에는 카드와 아래 구역이 안 보인다)", any(v < 1 for v in d["h0"]["four"]) and any(v < 1 for v in d["h0"]["secs"]), {k: [round(v, 2) for v in d["h0"][k]] for k in d["h0"]})
    R.ok("줄임: 카드가 바로 뒤집힌다", r["flip"] == -1, r["flip"])
    R.ok("보통: 카드는 0.4초에 걸쳐 뒤집힌다", -1 < d["flip"], d["flip"])
    p = r["press"]
    R.ok("줄임: 누르자마자 카드가 제자리에 다 보인다", p["card"] == 1 and p["shift"] == "none", [p["card"], p["shift"]])
    R.ok("줄임: 장면 막대가 바로 끝 길이다", p["bar"] == r["after"][0] and p["bar"] > 0, [p["bar"], r["after"][0]])
    R.ok("줄임: 말의 자리의 말이 바로 다 보인다", p["chips"] and all(v == 1 for v in p["chips"]), p["chips"])
    R.ok("줄임: 머리의 막대가 바로 끝 길이다", p["meter"] == r["after"][1] and p["meter"] > 0, [p["meter"], r["after"][1]])
    R.ok("줄임: 뜻풀이 줄이 바로 보이고, 돌고 있는 움직임이 없다", all(v == 1 for v in p["gloss"]) and p["running"] == 0 and all(v == "none" for v in p["pop"]), [p["gloss"], p["running"], p["pop"]])
    R.ok("줄임: 불러오는 동안의 뼈대도 흐르지 않는다", r["shim"] == "none" and d["shim"] == "shimmer", [r["shim"], d["shim"]])
    R.ok("줄임: 점수판의 칸을 누르면 그 회로 바로 간다", abs(r["jump"] - 58) <= 2, r["jump"])
    q = d["press"]
    R.ok("보통: 같은 순간에 카드, 막대, 말의 자리는 아직 움직이는 중이다", q["card"] < 1 and q["bar"] < d["after"][0] and all(v < 1 for v in q["chips"]) and q["running"] > 0 and q["meter"] < d["after"][1], [q["card"], q["bar"], q["chips"][:3], q["running"], q["meter"]])
    R.ok("보통: 점수판의 칸을 누르면 부드럽게 굴러간다", d["jump"] > 60, d["jump"])
    R.check("줄임과 보통: 카드의 내용이 같다", r["card"], d["card"])
    R.check("줄임과 보통: 전 타석의 표시가 같다", r["halves"], d["halves"])
    R.check("줄임과 보통: 끝난 뒤의 막대 길이가 같다", r["after"], d["after"])

BEATS = """async sel => {
  const groupOf = el => el.closest('.gls') ? 'gloss' : el.matches('.u') ? 'word' : el.matches('.card-in') ? 'card' : el.closest('.barx') ? 'bars' : el.closest('.meter') ? 'meter' : el.closest('#mini') ? 'mini'
    : el.matches('.chip') ? 'chip:' + el.dataset.chip : el.closest('.flash, .sum') ? 'flash' : el.closest('.quiz') ? 'quiz' : el.matches('.rise') ? 'rise:' + [...el.parentElement.children].indexOf(el) : el.matches('.pill') ? 'pill' : el.closest('.line') ? 'cell' : el.closest('.hend') ? 'hend' : 'other:' + el.className;
  const w = e => e.getBoundingClientRect().width, watch = () => [...document.querySelectorAll('#card .barx i, .meter .bar i')];
  const lastW = new Map(), out = [], t0 = performance.now();
  document.querySelector(sel).click();
  await new Promise(done => {
    const tick = () => {
      const now = performance.now() - t0, on = new Set();
      for (const a of document.getAnimations()) {
        const t = a.effect && a.effect.getComputedTiming(), el = a.effect && a.effect.target;
        if (!t || !el || a.playState !== 'running' || t.localTime === null) continue;
        if (t.localTime >= t.delay && t.localTime < t.delay + t.activeDuration) on.add(groupOf(el));
      }
      for (const el of watch()) { const x = w(el), p = lastW.get(el); if (p !== undefined && Math.abs(x - p) > 0.05) on.add(groupOf(el)); lastW.set(el, x); }
      out.push([Math.round(now), [...on].sort()]);
      if (now > 2400) done(); else requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
  return out;
}"""

def beats(R):
    """한 번에 움직이는 것이 셋을 넘지 않는지. 누른 뒤 2.4초 동안 프레임마다 움직이고 있는 것을 센다"""
    env = R.env
    n = R.side(env.NEW + "#/read", "새 화면(박자)", reduced_motion="no-preference"); n.ready()
    def run(name, sel, before=None):
        n.page.locator(sel).first.scroll_into_view_if_needed(); time.sleep(0.4)
        if before: before()
        tl = n.js(BEATS, sel)
        most = max(len(g) for _, g in tl); kinds = sorted({x.split(":")[0] for _, g in tl for x in g})
        steps = []
        for t, g in tl:
            g2 = sorted({x.split(":")[0] + (":" + str(sum(1 for y in g if y.startswith("chip"))) if x.startswith("chip") else "") for x in g})
            if not steps or steps[-1][1] != g2: steps.append((t, g2))
        last = max((t for t, g in tl if g), default=0)
        R.ok(f"{name}: 한 번에 움직이는 것이 셋을 넘지 않는다", most <= 3, f"가장 많을 때 {most}개, 끝난 때 {last}ms, 움직인 것 {kinds}")
        print("      " + " → ".join(f"{t}ms {'+'.join(g) or '없음'}" for t, g in steps[:40]))
        return tl
    run("3회말 lays out", TARGETS[0][1])
    R.ok("처음 눌렀을 때 바뀐 숫자만 튄다 (공부할 말, 머리와 탭 줄)", n.js("document.querySelectorAll('.num.pop').length") == 2, n.js("[...document.querySelectorAll('.num.pop')].map(e => e.parentElement.textContent)"))
    R.ok("카드가 열릴 때 상태 딱지는 움직이지 않는다", n.js("document.querySelectorAll('#card .pill.chg').length") == 0)
    run("9회말 laces (말이 열두 개인 카드)", TARGETS[2][1])
    run("카드 안의 다른 말", '#card .cross .up .chip')
    run("카드에서 아는 말로", '#card [data-mark="known"]')
    R.ok("카드가 열려 있는 동안 상태가 바뀌면 딱지가 움직인다", n.js("document.querySelectorAll('#card .pill.known.chg').length") == 1)
    n.click('#card .close', 0.5)
    run("이 회 다 읽었어요 (3회말)", '[data-done="3B"]')
    run("복습에서 뜻 보기", '#h-3B .rev button')
    n.close()

def pick(R):
    """날짜와 경기 고르기. 2026-10-28 말고는 실제로 부르지 않는다. 다른 날짜의 경기 목록은 여기서 지어낸 것(팀 이름도 가짜)을 돌려주고, 그 경기의 자료는 막는다.
    두 화면이 같은 주소를 같은 횟수로 부르는지, 같은 목록과 안내를 보이는지 본다"""
    env = R.env
    team = lambda n, sc=None: {"team": {"name": n}, **({"score": sc} if sc is not None else {})}
    SCHED = {"dates": [{"games": [
        {"gamePk": 900001, "status": {"detailedState": "Scheduled"}, "teams": {"away": team("Away A"), "home": team("Home A")}},
        {"gamePk": 900002, "status": {"detailedState": "Final"}, "teams": {"away": team("Away B", 3), "home": team("Home B", 2)}},
        {"gamePk": 900003, "status": {"detailedState": "Postponed"}, "teams": {"away": team("Away C"), "home": team("Home C")}},
        {"gamePk": 900004, "status": {"detailedState": "Delayed Start"}, "teams": {"away": team("Away D"), "home": team("Home D")}}]}]}
    def mock(route):
        url = route.request.url
        if "date=2026-10-28" in url or "/game/849799/" in url: return env.handle(route)
        if "/v1/schedule" in url and "date=2026-01-15" in url: return route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=json.dumps({"dates": []}))
        if "/v1/schedule" in url and "date=2026-07-04" in url: return route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=json.dumps(SCHED))
        return route.abort()
    n = R.side(env.NEW + "#/read", "새 화면(날짜 고르기)", route=mock); n.ready()
    o = R.side(env.OLD + "?lang=en&tab=read", "예전 화면(날짜 고르기)", route=mock); o.ready()
    GAMES = "({ note: [...document.querySelectorAll('#games .note')].map(e => e.textContent), games: [...document.querySelectorAll('#games .game')].map(b => [b.dataset.pk, b.textContent, b.getAttribute('aria-pressed')]), halves: document.querySelectorAll('.half').length, head: !!document.querySelector('.ghead h2'), date: document.querySelector('#date').value })"
    ERR_N = "[...document.querySelectorAll('.err p')].map(e => e.textContent)"; ERR_O = "[...document.querySelectorAll('#msg .err')].map(e => e.textContent)"
    def step(name, do, settle=1.2, read_tab=False):
        bn, bo = len(n.reqs), len(o.reqs)
        do(n); do(o)
        n.page.wait_for_timeout(int(settle * 1000)); o.page.wait_for_timeout(400)   # time.sleep으로는 응답을 돌려주는 쪽이 돌지 않는다
        if read_tab: o.page.click('#tabs [data-tab="read"]'); o.page.wait_for_timeout(300)   # 예전 화면은 새 경기를 예습 탭에서 연다. 읽기로 옮겨 놓고 견준다
        rn, ro = sorted(n.reqs[bn:]), sorted(o.reqs[bo:])
        R.check(f"{name}: 부르는 주소와 횟수", rn, ro)
        gn, go = n.js(GAMES), o.js(GAMES)
        pn, po = [g.pop() for g in gn["games"]], [g.pop() for g in go["games"]]
        R.check(f"{name}: 경기 목록과 화면", gn, go)
        if pn != po: print(f"      (알림) 눌린 경기 단추가 다르다: 새 화면 {pn}, 예전 화면 {po}")
        en_, eo = n.js(ERR_N), o.js(ERR_O)
        cut = lambda xs: [x.split("). ")[0] for x in xs]   # 안내의 앞부분(무엇을, 왜)까지. 뒤의 권하는 말은 지시서대로 바꿨다
        R.check(f"{name}: 실패 안내의 앞부분", cut(en_), cut(eo))
        print(f"      부른 주소 {len(rn)}개:", [u.split("?")[0] + ("?date=" + u.split("date=")[1][:10] if "date=" in u else "") for u in rn], "| 목록", len(n.js(GAMES)["games"]), "| 안내", en_)
    step("경기가 없는 날로 바꾸기", lambda s: s.page.fill("#date", "2026-01-15"))
    n.shot("pick-1-empty")
    step("경기가 여럿인 날로 바꾸기 (끝난 첫 경기를 연다)", lambda s: s.page.fill("#date", "2026-07-04"))
    n.shot("pick-2-games")
    step("끝나지 않은 경기를 누르기", lambda s: s.page.click('.game[data-pk="900001"]'))
    R.ok("실패 안내에 인터넷 연결을 확인해 달라는 말과 다시 불러오기 단추가 있다", "인터넷 연결을 확인해 주세요" in n.page.locator(".err").inner_text() and n.page.locator(".err button").count() == 1, n.page.locator(".err").inner_text().replace("\n", " | "))
    tab_o = o.js("document.querySelector('#tabs .tab[aria-selected=true]').textContent")
    step("원래 날짜로 돌아오기", lambda s: s.page.fill("#date", "2026-10-28"), 2.0, read_tab=True)
    print("      (알림) 예전 화면이 새 경기를 연 탭:", tab_o)
    R.check("원래 날짜로 돌아온 뒤의 전 타석", n.halves(), o.halves())
    R.check("원래 날짜로 돌아온 뒤의 머리", n.head(), o.head())
    step("같은 경기를 다시 누르기", lambda s: s.page.click('.game[data-pk="849799"]'), 2.0, read_tab=True)
    R.check("같은 경기를 다시 누른 뒤의 전 타석", n.halves(), o.halves())
    n.close(); o.close()

RECAP = """() => {
  const norm = s => (s == null ? null : s.replace(/\\s+/g, " ").trim()), v = document.querySelector(".recap");
  const unit = u => [u.dataset.id, u.textContent, ["new", "study", "known"].find(c => u.classList.contains(c)), u.dataset.o || "", u.classList.contains("sel")];
  return { lead: v ? norm(v.querySelector(".lead").textContent) : null, by: v ? [...v.querySelectorAll(".by")].map(b => b.textContent) : [],
    order: v ? [...v.querySelectorAll(".lead, [data-s], .gls, .by, hr")].map(e => (e.matches(".lead") ? "lead" : e.matches(".gls") ? "g:" + e.dataset.g : e.matches(".by") ? "by" : e.tagName === "HR" ? "hr" : e.tagName + ":" + e.dataset.s)) : [],
    sents: v ? [...v.querySelectorAll("[data-s]")].map(s => ({ key: s.dataset.s, cls: [...s.classList].sort().join(" "), lang: s.lang, text: s.textContent, units: [...s.querySelectorAll(".u")].map(unit), basics: [...s.querySelectorAll(".b")].map(b => [b.dataset.b, b.textContent]) })) : [],
    note: [...document.querySelectorAll("#view > .note, .col > .note")].map(n => n.textContent) };
}"""
FIRST = """sel => { const u = document.querySelector(sel); if (!u) return null; const s = u.closest('[data-s]'); return [s.dataset.s, [...s.querySelectorAll('.u, .b')].indexOf(u), u.dataset.id || u.dataset.b]; }"""
ENTER = """async sel => { document.querySelector(sel).click(); await new Promise(r => setTimeout(r, 80));
  return { rise: [...document.querySelectorAll('.recap .rise')].slice(0, 8).map(e => Math.round(100 * +getComputedStyle(e).opacity) / 100), running: document.getAnimations().filter(a => a.effect && a.effect.target && a.effect.target.matches('.rise')).length }; }"""

def recap(R):
    """기사 화면. 같은 경기의 리캡 기사를 예전 화면과 견준다: 안내 글의 숫자, 제목과 문단, 표현의 자리와 열쇠와 표시, 누른 뒤의 뜻풀이 줄과 카드와 기록"""
    env = R.env
    def pair(label, qn, qo, **kw):
        n = R.side(env.NEW + qn, f"새 화면(기사, {label})", **kw); n.page.wait_for_selector(".recap, .col > .note", timeout=WAIT); time.sleep(1.4)
        o = R.side(env.OLD + qo, f"예전 화면(기사, {label})", **kw); o.page.wait_for_selector(".recap, #view > .note", timeout=WAIT); time.sleep(0.5)
        return n, o
    def same(tag, n, o):
        a, b = n.js(RECAP), o.js(RECAP)
        R.check(f"[기사 {tag}] 안내 글과 그 안의 숫자", a["lead"], b["lead"])
        R.check(f"[기사 {tag}] 제목, 글쓴이, 문단의 차례", [a["order"], a["by"], a["note"]], [b["order"], b["by"], b["note"]])
        R.check(f"[기사 {tag}] 제목과 문단: 문장, 표현의 자리와 열쇠와 표시", a["sents"], b["sents"])
        return a
    def press(tag, n, o, first, what):   # 두 화면에서 같은 자리의 말을 누른다
        pos = n.js(FIRST, first)
        if not R.ok(f"[기사 {tag}] {what}: 누를 말이 있다", pos is not None, pos and pos[1:]): return None
        sel = f'.recap [data-s="{pos[0]}"] :is(.u, .b) >> nth={pos[1]}'
        n.click(sel, 1.6); o.click(sel, 0.5)
        R.check(f"[기사 {tag}] {what}: 문장 아래의 뜻풀이 줄", n.gls(pos[0]), o.gls(pos[0]))
        R.check(f"[기사 {tag}] {what}: 카드", n.card(), o.card())
        R.check(f"[기사 {tag}] {what}: 머리와 작은 진도", [n.head(), n.js(MINI)], [o.head(), o.js(MINI)])
        R.check(f"[기사 {tag}] {what}: 제목과 문단의 표시", n.js(RECAP)["sents"], o.js(RECAP)["sents"])
        return pos
    # 영어
    n, o = pair("영어", "#/recap", "?lang=en&tab=recap")
    R.check("[기사 영어] 부르는 주소와 횟수", sorted(n.reqs), sorted(o.reqs))
    a = same("영어", n, o)
    print("    문단", len(a["sents"]) - 1, "표현", sum(len(x["units"]) for x in a["sents"]), "| 안내 글의 숫자:", [w for w in a["lead"].split() if w[0].isdigit()])
    R.check("[기사 영어] 머리, 탭, 작은 진도", [n.head(), n.js(TABS_N), n.js(MINI)], [o.head(), o.js(TABS_O), o.js(MINI)])
    R.check("[기사 영어] 고른 말이 없을 때의 카드", n.card(), o.card())
    n.shot("recap-1-top")
    press("영어", n, o, ".recap p.sent .u.new", "문단의 말을 누르면")
    n.shot("recap-2-card")
    press("영어", n, o, ".recap h2.sent .u", "제목의 말을 누르면")
    R.check("[기사 영어] 누른 뒤의 공부 기록 (새 pbw3 = 예전 pbw2)", store(n, "pbw3"), store(o, "pbw2"))
    # 읽기에서 1회초를 다 읽으면 아는 말이 생긴다. 기사로 돌아오면 안내 글의 숫자가 그만큼 바뀐다
    n.click('#tabs .tab[href="#/read"]', 0.9); o.click('#tabs [data-tab="read"]', 0.5)
    n.click('[data-done="1T"]', 1.0); o.click('[data-done="1T"]', 0.5)
    n.click('#tabs .tab[href="#/recap"]', 1.2); o.click('#tabs [data-tab="recap"]', 0.5)
    a = same("영어, 1회초를 읽은 뒤", n, o)
    print("    안내 글의 숫자:", [w for w in a["lead"].split() if w[0].isdigit()])
    R.check("[기사 영어] 읽기에 다녀온 뒤에도 뜻풀이 줄이 남아 있다", n.js(GLS_ALL), o.js(GLS_ALL))
    pos = n.js(FIRST, ".recap .sent .u.known")
    if R.ok("[기사 영어] 아는 말이 기사에도 나온다", pos is not None, pos and pos[1:]):
        sel = f'.recap [data-s="{pos[0]}"] .u >> nth={pos[1]}'
        n.click(sel, 1.4); o.click(sel, 0.5)
        ln, lo = n.js(RECAP)["lead"], o.js(RECAP)["lead"]
        print("    (알림) 아는 말을 누른 직후의 안내 글:", "같다" if ln == lo else "다르다", [w for w in ln.split() if w[0].isdigit()], [w for w in lo.split() if w[0].isdigit()], "(새 화면, 예전 화면)")
        R.check("[기사 영어] 아는 말을 누른 뒤: 표시, 카드, 머리", [n.js(RECAP)["sents"], n.card(), n.head()], [o.js(RECAP)["sents"], o.card(), o.head()])
        o.click('#tabs [data-tab="recap"]', 0.5)   # 예전 화면은 다시 그려야 안내 글의 숫자가 바뀐다
        R.check("[기사 영어] 아는 말을 누른 뒤의 안내 글 (예전 화면을 다시 그린 뒤)", n.js(RECAP)["lead"], o.js(RECAP)["lead"])
    R.check("[기사 영어] 끝난 뒤의 공부 기록", store(n, "pbw3"), store(o, "pbw2"))
    # 두 언어 같이 보기를 켜고, 언어를 바꾼다
    n.click("#both", 0.9); o.click("#both", 0.5)
    same("영어에서 두 언어 같이 보기를 켠 뒤", n, o)
    n.click('.seg button:has-text("스페인어")', 1.4); o.click('[data-setlang="es"]', 0.5)
    same("스페인어로 바꾼 뒤", n, o)
    R.check("[기사] 언어를 바꾼 뒤의 머리와 카드", [n.head(), n.card()], [o.head(), o.card()])
    # 점수판의 칸을 누르면 읽기로 가서 그 회를 보인다
    before = len(n.reqs)
    n.js("window.scrollTo(0, 0)"); n.click('[data-jump="3B"]', 1.0); o.js("window.scrollTo(0, 0)"); o.click('[data-jump="3B"]', 0.5)
    top = n.js("Math.round(document.querySelector('#h-3B').getBoundingClientRect().top)")
    R.ok("[기사] 점수판의 칸을 누르면 읽기로 가서 그 회가 위에 온다", n.js("location.hash") == "#/read" and 0 <= top <= 70 and o.js("document.querySelector('#tabs .tab[aria-selected=true]').textContent") == "2읽기", f"위에서 {top}px")
    # 탭으로 옮길 때 보이는 자리: 읽다가 옮기면 그 화면의 처음부터, 굴리지 않았으면 보던 자리 그대로
    n.js("document.querySelector('#h-5T').scrollIntoView()"); time.sleep(0.3); n.click('#tabs .tab[href="#/recap"]', 1.0)
    at = n.js("[Math.round(document.querySelector('#tabs').getBoundingClientRect().top), Math.round(document.querySelector('.recap .lead').getBoundingClientRect().top)]")
    R.ok("[기사] 읽다가 기사 탭을 누르면 탭 줄이 맨 위에 오고 기사의 처음부터 보인다", 0 <= at[0] <= 6 and 0 < at[1] < 160, at)
    n.js("window.scrollTo(0, 120)"); time.sleep(0.2); n.click('#tabs .tab[href="#/read"]', 0.9); y1 = n.js("Math.round(scrollY)")
    n.click('#tabs .tab[href="#/recap"]', 0.9); y2 = n.js("Math.round(scrollY)")
    R.ok("[기사] 탭 줄이 위에 붙기 전이면 탭을 오가도 보던 자리에 그대로 있다", y1 == 120 and y2 == 120, [y1, y2])
    R.ok("[기사] 탭과 언어를 오가는 동안 API를 다시 부르지 않는다", len(n.reqs) == before and len(n.reqs) == len(o.reqs), f"{len(n.reqs)} / 예전 화면 {len(o.reqs)}")
    n.close(); o.close()
    # 스페인어: 기초 낱말도 누를 수 있다
    n, o = pair("스페인어", "?lang=es#/recap", "?lang=es&tab=recap")
    a = same("스페인어", n, o)
    print("    문단", len(a["sents"]) - 1, "표현", sum(len(x["units"]) for x in a["sents"]), "기초 낱말", sum(len(x["basics"]) for x in a["sents"]))
    pos = n.js(FIRST, ".recap p.sent .b")
    if R.ok("[기사 스페인어] 기초 낱말이 있다", pos is not None, pos and pos[1:]):
        sel = f'.recap [data-s="{pos[0]}"] :is(.u, .b) >> nth={pos[1]}'
        n.click(sel, 0.6); o.click(sel, 0.4)
        R.check("[기사 스페인어] 기초 낱말을 누르면 뜻풀이 줄", n.gls(pos[0]), o.gls(pos[0]))
    press("스페인어", n, o, ".recap p.sent .u.new", "문단의 말을 누르면")
    R.check("[기사 스페인어] 누른 뒤의 공부 기록", store(n, "pbw3"), store(o, "pbw2"))
    n.shot("recap-3-es"); n.close(); o.close()
    # 두 언어 같이 보기: 다른 언어의 기사가 줄 아래에 붙는다
    n, o = pair("두 언어", "?lang=en&both=1#/recap", "?lang=en&both=1&tab=recap")
    a = same("두 언어", n, o)
    R.ok("[기사 두 언어] 줄 아래에 다른 언어의 기사가 있다", a["order"].count("hr") == 1 and any(x.startswith("H2:es") for x in a["order"]), [x for x in a["order"] if x == "hr" or x.startswith("H2")])
    press("두 언어", n, o, '.recap p.sent[lang="es"] .u.new', "다른 언어 기사의 말을 누르면")
    n.js("document.querySelector('.recap hr').scrollIntoView({block:'center'})"); time.sleep(0.3); n.shot("recap-4-both"); n.close(); o.close()
    # 기사가 없는 언어: 받아 둔 응답에서 기사만 뺀 것을 두 화면에 똑같이 돌려준다
    def no_es(route):
        url = route.request.url
        if "/content?language=es" not in url or url not in env.cache: return env.handle(route)
        d = json.loads(env.cache[url][1]); d.pop("editorial", None)
        route.fulfill(status=200, headers={"content-type": "application/json;charset=UTF-8", "access-control-allow-origin": "*"}, body=json.dumps(d))
    n, o = pair("스페인어 기사가 없을 때", "?lang=es#/recap", "?lang=es&tab=recap", route=no_es)
    a, b = n.js(RECAP), o.js(RECAP)
    R.check("[기사] 그 언어의 기사가 없으면 없다고 적는다", [a["note"], a["sents"]], [b["note"], b["sents"]]); print("    안내:", a["note"])
    n.close(); o.close()
    n, o = pair("두 언어인데 다른 언어의 기사가 없을 때", "?lang=en&both=1#/recap", "?lang=en&both=1&tab=recap", route=no_es)
    a = same("다른 언어의 기사가 없을 때", n, o)
    R.ok("[기사] 다른 언어의 기사가 없으면 줄도 긋지 않는다", "hr" not in a["order"], a["order"][:4]); n.close(); o.close()
    # 좁은 화면
    vp = dict(viewport=(390, 844), device_scale_factor=2)
    n, o = pair("좁은 화면", "#/recap", "?lang=en&tab=recap", **vp)
    w = n.js(OVER); R.ok("[기사 좁은 화면] 옆으로 넘치지 않는다", w[0] <= w[1], w)
    same("좁은 화면", n, o); n.shot("recap-5-narrow")
    pos = n.js(FIRST, ".recap p.sent .u.new"); sel = f'.recap [data-s="{pos[0]}"] .u >> nth={pos[1]}'
    n.click(sel, 1.0); o.click(sel, 0.5)
    R.check("[기사 좁은 화면] 표현을 누르면 뜻풀이 줄이 먼저 나오고 카드는 아직 올라오지 않는다", [n.gls(pos[0]), n.js(SHEET)], [o.gls(pos[0]), o.js(SHEET)])
    g = f'.gls[data-g="{pos[0]}"] .ge'; n.click(g, 1.3); o.click(g, 0.5)
    R.check("[기사 좁은 화면] 뜻풀이 줄의 말을 누르면 카드가 올라온다", [n.js(SHEET), n.card()], [o.js(SHEET), o.card()])
    w = n.js(OVER); R.ok("[기사 좁은 화면] 누른 뒤에도 옆으로 넘치지 않는다", w[0] <= w[1], w); n.shot("recap-6-narrow-sheet")
    n.close(); o.close()
    # 키보드
    n, o = pair("키보드", "#/recap", "?lang=en&tab=recap")
    pos = n.js(FIRST, ".recap p.sent .u.new"); sel = f'.recap [data-s="{pos[0]}"] .u >> nth={pos[1]}'
    for side in (n, o): side.page.locator(sel).first.focus(); side.page.keyboard.press("Enter")
    time.sleep(1.6)
    R.check("[기사 키보드] Enter로 고르면 뜻풀이 줄과 카드", [n.gls(pos[0]), n.card()], [o.gls(pos[0]), o.card()])
    i0 = n.js(ACT)["i"]; n.page.keyboard.press("ArrowRight"); time.sleep(0.15); a1 = n.js(ACT)
    R.ok("[기사 키보드] 오른쪽 화살표는 다음 말로 옮긴다", a1["unit"] and a1["i"] == i0 + 1 and a1["ring"] != "none", [i0, a1["i"], a1["ring"]])
    n.page.keyboard.press("Escape"); time.sleep(0.5)
    R.ok("[기사 키보드] Esc로 카드를 닫으면 초점이 읽던 말로 돌아온다", n.card()["idle"] and n.js(ACT)["id"] == pos[2], n.js(ACT)["id"])
    n.close(); o.close()
    # 움직임: 줄이라는 설정이면 바로 다 보이고, 아니면 위에서부터 차례로 떠오른다
    got = {}
    for label, opts in [("줄임", dict(reduced_motion="reduce")), ("보통", dict(reduced_motion="no-preference"))]:
        n = R.side(env.NEW + "#/read", f"새 화면(기사, 움직임 {label})", **opts); n.ready()
        got[label] = n.js(ENTER, '#tabs .tab[href="#/recap"]'); time.sleep(1.5); got[label]["after"] = n.js("[...document.querySelectorAll('.recap .rise')].slice(0, 8).map(e => +getComputedStyle(e).opacity)")
        if label == "보통":
            n.click('#tabs .tab[href="#/read"]', 0.8); tl = n.js(BEATS, '#tabs .tab[href="#/recap"]')
            most = max(len(g) for _, g in tl); last = max((t for t, g in tl if g), default=0)
            R.ok("[기사 움직임] 기사로 옮길 때 한 번에 움직이는 것이 셋을 넘지 않는다", most <= 3 and last <= 1200, f"가장 많을 때 {most}개, 끝난 때 {last}ms, 움직인 것 {sorted({x for _, g in tl for x in g})}")
        n.close()
    r, d = got["줄임"], got["보통"]
    R.ok("[기사 움직임] 줄임: 옮기자마자 제목과 문단이 다 보인다", r["rise"] and all(v == 1 for v in r["rise"]) and r["running"] == 0, r)
    R.ok("[기사 움직임] 보통: 옮긴 직후에는 아래 문단이 아직 보이지 않고, 끝나면 다 보인다", any(v < 1 for v in d["rise"]) and d["running"] > 0 and all(v == 1 for v in d["after"]), d)

PREP = """() => {
  const norm = s => (s == null ? null : s.replace(/\\s+/g, " ").trim()), q = s => document.querySelector(s), t = s => { const n = q(s); return n ? norm(n.textContent) : null; };
  const f = q(".flash"), sm = q(".sum"), box = f || sm, s = f && f.querySelector(".sent");
  return { lead: t(".lead"), kind: f ? "card" : sm ? "sum" : null, dots: box ? [...box.querySelectorAll(".dots i")].map(i => i.className) : [],
    cnt: t(".flash .cnt"), sent: s ? { cls: [...s.classList].sort().join(" "), lang: s.lang, text: s.textContent, marks: [...s.querySelectorAll(".tgt")].map(m => m.textContent) } : null,
    ask: t(".flash .ask"), a: t(".flash .a"), more: t(".flash .more"), base: t(".flash .base"), keys: t(".flash .keys"), sum: sm ? norm(sm.querySelector("p").textContent) : null,
    buttons: box ? [...box.querySelectorAll("button")].map(b => [b.textContent, b.classList.contains("ghost")]) : [] };
}"""
PTNS = """() => {
  const norm = s => (s == null ? null : s.replace(/\\s+/g, " ").trim()), sec = document.querySelector(".ptns");
  if (!sec) return null;
  const unit = u => [u.dataset.id, u.textContent, ["new", "study", "known"].find(c => u.classList.contains(c)), u.dataset.o || "", u.classList.contains("sel")];
  return { h: sec.querySelector("h3").textContent, note: norm(sec.querySelector(".note").textContent), ptns: [...sec.querySelectorAll(".ptn")].map(p => { const r = p.querySelector(".ptr"), ex = p.querySelector(".pex");
    return { pn: p.querySelector(".pn").textContent, key: r.dataset.s, gkey: p.querySelector(".gls").dataset.g, pex: ex.textContent, pexLang: ex.lang, gls: [...p.querySelectorAll(".gls .ge")].map(e => [e.tagName, e.textContent]),
      row: [...r.children].map(c => (c.matches(".nm") ? ["P", c.textContent] : c.matches(".lt") ? ["L", norm(c.textContent), [...c.querySelectorAll(".b")].map(b => [b.dataset.b, b.textContent])]
        : ["S", [...c.children].map(x => [unit(x.querySelector(".u")), (x.querySelector("small") || {}).textContent || ""])])) }; }) };
}"""
SEED = "(() => {{ if (!localStorage.getItem('{key}')) localStorage.setItem('{key}', JSON.stringify({val})); }})()"
FC = """async sel => { const el = document.querySelector(sel); if (el) el.click(); else document.dispatchEvent(new KeyboardEvent('keydown', { key: '1', bubbles: true })); await new Promise(r => setTimeout(r, 70));
  const c = document.querySelector('.flash .fc, .sum'); return { op: Math.round(100 * +getComputedStyle(c).opacity) / 100, running: document.getAnimations().length }; }"""

def prep(R):
    """예습 화면. 카드 넘기기(무엇을 내는지, 문장 속의 칠한 말, 뜻을 본 뒤 답하는 차례, 답에 따른 기록)와 이 경기의 문형을 예전 화면과 견준다"""
    env = R.env
    def pair(label, qn, qo, seed=None, **kw):
        mk = lambda key: SEED.format(key=key, val=json.dumps(seed)) if seed else None
        n = R.side(env.NEW + qn, f"새 화면(예습, {label})", init=mk("pbw3"), **kw); n.page.wait_for_selector(".prep .flash, .prep .sum", timeout=WAIT); time.sleep(1.2)
        o = R.side(env.OLD + qo, f"예전 화면(예습, {label})", init=mk("pbw2"), **kw); o.page.wait_for_selector(".flash, .sum", timeout=WAIT); time.sleep(0.5)
        return n, o
    def state(n, o): return [n.js(PREP), n.head(), n.js(MINI)], [o.js(PREP), o.head(), o.js(MINI)]
    def do(tag, n, o, what, name, settle=1.0):   # 두 화면에서 같은 일을 한다. 단추는 [data-prep], 글쇠는 그대로 누른다
        for side, wait in ((n, settle), (o, 0.4)):
            if what.startswith("key:"): side.page.keyboard.press(what[4:])
            else: side.page.locator(f'[data-prep="{what}"]').first.click()
            time.sleep(wait)
        a, b = state(n, o)
        R.check(f"[예습 {tag}] {name}: 카드, 머리, 작은 진도", a, b)
        return a[0]
    def walk(tag, n, o, answers):   # 남은 카드를 끝까지 넘긴다. 뜻을 보고 답한다
        seen = []
        for i in range(12):
            a = n.js(PREP)
            if a["kind"] != "card": break
            seen.append((a["cnt"].split(". ", 1)[1], a["sent"]["cls"], a["sent"]["marks"][:1]))
            for side, wait in ((n, 0.45), (o, 0.25)): side.page.keyboard.press("Space"); time.sleep(wait)
            x, y = n.js(PREP), o.js(PREP)
            if x != y: R.check(f"[예습 {tag}] {i + 1}번째 카드의 뜻", x, y)
            for side, wait in ((n, 0.45), (o, 0.25)): side.page.keyboard.press(answers[i % len(answers)]); time.sleep(wait)
        time.sleep(0.6)
        a, b = state(n, o)
        R.check(f"[예습 {tag}] 끝까지 넘긴 뒤: 마친 안내, 머리, 작은 진도", a, b)
        return seen, a[0]
    # 영어, 기록이 비어 있을 때
    n, o = pair("영어", "#/prep", "?lang=en&tab=prep")
    R.check("[예습 영어] 부르는 주소와 횟수", sorted(n.reqs), sorted(o.reqs))
    a, b = state(n, o)
    R.check("[예습 영어] 첫 카드, 머리, 작은 진도", a, b)
    R.check("[예습 영어] 탭과 고른 말이 없을 때의 카드", [n.js(TABS_N), n.card()], [o.js(TABS_O), o.card()])
    pa, pb = n.js(PTNS), o.js(PTNS)
    R.check("[예습 영어] 이 경기의 문형: 틀, 갈아 끼우는 말과 횟수, 예문", pa, pb)
    print("    카드", len(a[0]["dots"]), "장 | 첫 카드:", a[0]["cnt"], "| 칠한 말", len(a[0]["sent"]["marks"]), "곳 | 문형", len(pa["ptns"]) if pa else 0, "개:", [x["pn"] for x in pa["ptns"]] if pa else [])
    n.shot("prep-1-card")
    do("영어", n, o, "show", "뜻 보기를 누르면"); n.shot("prep-2-shown")
    do("영어", n, o, "k", "알고 있었어요를 누르면")
    do("영어", n, o, "key:2", "뜻을 보기 전에 2(모르는 말)를 누르면 뜻부터 보인다")
    x = do("영어", n, o, "key:2", "한 번 더 2를 누르면 공부할 말이 되고 넘어간다")
    R.ok("[예습 영어] 점들이 답한 결과를 보여 준다 (알았다, 몰랐다, 지금)", x["dots"][:3] == ["k", "s", "cur"], x["dots"])
    do("영어", n, o, "key:Space", "스페이스는 뜻 보기")
    do("영어", n, o, "key:1", "1은 아는 말")
    do("영어", n, o, "k", "뜻을 보기 전에 이미 알아요를 누르면")
    do("영어", n, o, "show", "다음 카드에서 뜻 보기를 누르면")
    do("영어", n, o, "s", "몰랐어요를 누르면")
    R.check("[예습 영어] 답한 뒤의 공부 기록 (새 pbw3 = 예전 pbw2)", store(n, "pbw3"), store(o, "pbw2"))
    seen, end = walk("영어", n, o, ["1", "2"])
    R.ok("[예습 영어] 다 넘기면 마친 안내와 단추 둘이 나온다", end["kind"] == "sum" and [x[0] for x in end["buttons"]] == ["읽기 시작", "낯선 말 더 예습하기"], end["sum"])
    print("    마친 안내:", end["sum"]); n.shot("prep-3-done")
    R.check("[예습 영어] 다 넘긴 뒤의 공부 기록", store(n, "pbw3"), store(o, "pbw2"))
    # 문형의 말을 누른다
    sel = ".ptns .ptr .u.new"
    if R.ok("[예습 영어] 문형에 누를 말이 있다", n.page.locator(sel).count() > 0 and n.page.locator(sel).count() == o.page.locator(sel).count(), n.page.locator(sel).count()):
        n.click(sel, 1.6); o.click(sel, 0.5)
        R.check("[예습 영어] 문형의 말을 누르면 그 틀 아래의 뜻풀이 줄과 표시", n.js(PTNS), o.js(PTNS))
        R.check("[예습 영어] 문형의 말을 누른 뒤: 카드, 머리, 공부 기록", [n.card(), n.head(), store(n, "pbw3")], [o.card(), o.head(), store(o, "pbw2")])
        n.js("document.querySelector('.ptns').scrollIntoView({block:'start'})"); time.sleep(0.3); n.shot("prep-4-patterns"); n.js("window.scrollTo(0, 0)"); o.js("window.scrollTo(0, 0)")
    # 낯선 말 더 예습하기: 이미 낸 말은 다시 내지 않는다
    first = do("영어", n, o, "again", "낯선 말 더 예습하기를 누르면 새 묶음")
    R.ok("[예습 영어] 새 묶음은 카드로 시작한다", first["kind"] == "card" and first["dots"][0] == "cur", first["cnt"])
    seen2, _ = walk("영어, 둘째 묶음", n, o, ["2", "1", "1"])
    print("    둘째 묶음", len(seen2), "장")
    R.check("[예습 영어] 둘째 묶음 뒤의 공부 기록", store(n, "pbw3"), store(o, "pbw2"))
    # 읽기 시작: 읽기로 가고, 예습에서 답한 것이 읽기 화면의 표시에 그대로 보인다
    n.click('.sum .btn:has-text("읽기 시작")', 1.2); o.click('.sum [data-tab="read"]', 0.6)
    at = n.js("[location.hash, Math.round(document.querySelector('#tabs').getBoundingClientRect().top)]")
    R.ok("[예습 영어] 읽기 시작을 누르면 읽기로 가고 탭 줄이 맨 위에 온다", at[0] == "#/read" and 0 <= at[1] <= 6, at)
    R.check("[예습 영어] 예습 뒤의 읽기 화면: 전 타석의 표시와 머리", [n.halves(), n.head()], [o.halves(), o.head()])
    # 언어를 바꾸면 예습을 새로 고른다
    n.click('#tabs .tab[href="#/prep"]', 0.9); o.click('#tabs [data-tab="prep"]', 0.5)
    a, b = state(n, o); R.check("[예습 영어] 읽기에 다녀와도 예습은 하던 데서 이어진다", a, b)
    n.click('.seg button:has-text("스페인어")', 1.3); o.click('[data-setlang="es"]', 0.5)
    a, b = state(n, o); R.check("[예습] 언어를 바꾸면 그 언어의 예습을 새로 고른다", a, b)
    R.check("[예습] 언어를 바꾼 뒤의 문형", n.js(PTNS), o.js(PTNS))
    before = len(n.reqs); R.ok("[예습] 탭과 언어를 오가는 동안 API를 다시 부르지 않는다", len(n.reqs) == len(o.reqs) == 5, [len(n.reqs), len(o.reqs)])
    # 미리 넣어 둘 기록을 예전 화면에서 고른다: 이 경기에 나오는 말과 나오지 않는 말
    keys = o.js("""(() => { const U = LEX.en.units, gu = gameUnits('en'); const inGame = [...gu.entries()].filter(([k]) => U[k].ko).sort((a, b) => b[1].n - a[1].n).map(x => x[0]);
      const away = Object.keys(U).filter(k => U[k].ko && !gu.has(k)).sort((a, b) => U[b].f - U[a].f).slice(0, 4); return { inGame, away, all: [...gu.keys()] }; })()""")
    n.close(); o.close()
    # 지난번에 몰랐던 말이 있을 때: 이 경기에 나오는 것이 먼저, 이 경기에 나오지 않는 것은 말만 보인다
    seed = {"lang": "en", "both": False, "read": [], "known": {"en": keys["inGame"][:3], "es": []}, "study": {"en": keys["inGame"][3:5] + keys["away"], "es": []}}
    n, o = pair("지난번에 몰랐던 말", "#/prep", "?lang=en&tab=prep", seed=seed)
    a, b = state(n, o)
    R.check("[예습 지난번에 몰랐던 말] 첫 카드, 머리, 작은 진도", a, b)
    seen, end = walk("지난번에 몰랐던 말", n, o, ["1", "2"])
    R.ok("[예습 지난번에 몰랐던 말] 몰랐던 말이 먼저 나오고, 이 경기에 나오지 않는 말은 셋까지 말만 보인다",
         seen[0][0].startswith("지난번에 몰랐던 말입니다. 이 경기에") and sum(1 for x in seen if "sent lone" in x[1] or "lone sent" in x[1]) == 3 and sum(1 for x in seen if x[0].endswith("이 경기에는 나오지 않습니다.")) == 3, [x[0] for x in seen[:6]])
    n.shot("prep-5-away")
    R.check("[예습 지난번에 몰랐던 말] 다 넘긴 뒤의 공부 기록", store(n, "pbw3"), store(o, "pbw2"))
    n.close(); o.close()
    # 예습할 말이 없을 때
    seed = {"lang": "en", "both": False, "read": [], "known": {"en": keys["all"], "es": []}, "study": {"en": [], "es": []}}
    n, o = pair("예습할 말이 없을 때", "#/prep", "?lang=en&tab=prep", seed=seed)
    a, b = state(n, o)
    R.check("[예습] 낯선 말이 없으면 바로 읽으라고 안내한다", a, b); print("    안내:", a[0]["sum"], a[0]["buttons"])
    n.close(); o.close()
    # 스페인어: 문형의 기초 낱말도 누를 수 있다
    n, o = pair("스페인어", "?lang=es#/prep", "?lang=es&tab=prep")
    a, b = state(n, o)
    R.check("[예습 스페인어] 첫 카드, 머리, 작은 진도", a, b)
    pa, pb = n.js(PTNS), o.js(PTNS)
    R.check("[예습 스페인어] 이 경기의 문형", pa, pb)
    print("    카드", len(a[0]["dots"]), "장 | 문형", len(pa["ptns"]) if pa else 0, "개 | 기초 낱말", sum(len(c[2]) for x in pa["ptns"] for c in x["row"] if c[0] == "L") if pa else 0)
    do("스페인어", n, o, "show", "뜻 보기를 누르면")
    do("스페인어", n, o, "s", "몰랐어요를 누르면")
    if R.ok("[예습 스페인어] 문형에 기초 낱말이 있다", n.page.locator(".ptns .lt .b").count() > 0, n.page.locator(".ptns .lt .b").count()):
        n.click(".ptns .lt .b", 0.6); o.click(".ptns .lt .b", 0.4)
        R.check("[예습 스페인어] 문형의 기초 낱말을 누르면 뜻풀이 줄", n.js(PTNS), o.js(PTNS))
    n.click(".ptns .ptr .u", 1.5); o.click(".ptns .ptr .u", 0.5)
    R.check("[예습 스페인어] 문형의 말을 누르면: 뜻풀이 줄, 카드, 공부 기록", [n.js(PTNS), n.card(), store(n, "pbw3")], [o.js(PTNS), o.card(), store(o, "pbw2")])
    cn, co = n.js(PREP)["cnt"], o.js(PREP)["cnt"]
    print("    (알림) 지금 카드의 말을 문형에서 누른 직후의 카드 머리글:", "같다" if cn == co else "다르다", "| 새 화면:", cn, "| 예전 화면:", co)
    for side in (n, o): side.js("document.activeElement.blur()")   # 초점이 문형의 말에 있으면 두 화면 모두 글쇠를 가로채지 않는다
    walk("스페인어", n, o, ["1", "2", "2"])
    R.check("[예습 스페인어] 다 넘긴 뒤의 공부 기록", store(n, "pbw3"), store(o, "pbw2"))
    n.shot("prep-6-es"); n.close(); o.close()
    # 두 언어 같이 보기
    n, o = pair("두 언어", "?lang=en&both=1#/prep", "?lang=en&both=1&tab=prep")
    a, b = state(n, o)
    R.check("[예습 두 언어] 첫 카드, 머리, 문형", [a, n.js(PTNS)], [b, o.js(PTNS)])
    n.click(".ptns .ptr .u", 1.5); o.click(".ptns .ptr .u", 0.5)
    R.check("[예습 두 언어] 문형의 말을 누르면 카드에 다른 언어의 말도 나온다", n.card(), o.card())
    n.close(); o.close()
    # 좁은 화면
    vp = dict(viewport=(390, 844), device_scale_factor=2)
    n, o = pair("좁은 화면", "#/prep", "?lang=en&tab=prep", **vp)
    w = n.js(OVER); R.ok("[예습 좁은 화면] 옆으로 넘치지 않는다", w[0] <= w[1], w)
    a, b = n.js(PREP), o.js(PREP); a.pop("keys"); b.pop("keys")   # 키보드 안내는 좁은 화면에서 감춘다(글은 같다)
    R.check("[예습 좁은 화면] 첫 카드", a, b)
    n.js("document.querySelector('.flash').scrollIntoView({block:'center'})"); time.sleep(0.3); n.shot("prep-7-narrow")
    do("좁은 화면", n, o, "show", "뜻 보기를 누르면"); do("좁은 화면", n, o, "s", "몰랐어요를 누르면")
    n.click(".ptns .ptr .u", 1.0); o.click(".ptns .ptr .u", 0.5)
    R.check("[예습 좁은 화면] 문형의 말을 누르면 뜻풀이 줄이 먼저 나오고 카드는 아직 올라오지 않는다", [n.js(PTNS), n.js(SHEET)], [o.js(PTNS), o.js(SHEET)])
    w = n.js(OVER); R.ok("[예습 좁은 화면] 누른 뒤에도 옆으로 넘치지 않는다", w[0] <= w[1], w)
    n.js("document.querySelector('.ptns').scrollIntoView({block:'start'})"); time.sleep(0.3); n.shot("prep-8-narrow-patterns"); n.close(); o.close()
    # 키보드로 단추를 누른 뒤에도 이어서 넘길 수 있다
    n = R.side(env.NEW + "#/prep", "새 화면(예습, 키보드)"); n.page.wait_for_selector(".prep .flash", timeout=WAIT); time.sleep(1.0)
    n.page.locator('[data-prep="show"]').focus(); n.page.keyboard.press("Enter"); time.sleep(0.5)
    f = n.js("[document.activeElement.className, !!document.querySelector('.flash .a')]")
    R.ok("[예습 키보드] 단추를 Enter로 누르면 뜻이 보이고 초점이 카드에 남는다", f[0] == "flash" and f[1], f)
    n.page.keyboard.press("1"); time.sleep(0.6); x = n.js(PREP)
    R.ok("[예습 키보드] 이어서 1을 누르면 넘어간다", x["dots"][:2] == ["k", "cur"] and x["a"] is None, x["dots"][:3])
    n.page.keyboard.press("Tab"); time.sleep(0.2)
    R.ok("[예습 키보드] Tab을 누르면 카드 안의 첫 단추로 간다", n.js("document.activeElement.textContent") == "뜻 보기", n.js("document.activeElement.textContent"))
    n.page.locator(".ptns .ptr .u").first.focus(); n.page.keyboard.press("1"); time.sleep(0.4); y = n.js(PREP)
    R.ok("[예습 키보드] 문형의 말에 초점이 있을 때는 1을 눌러도 카드가 넘어가지 않는다", y["dots"] == x["dots"], y["dots"][:3])
    for _ in range(12):   # 단추를 키보드로만 눌러 끝까지 간다
        b = n.page.locator('.flash [data-prep="k"]')
        if not b.count(): break
        b.first.focus(); n.page.keyboard.press("Enter"); time.sleep(0.4)
    f = n.js("[document.activeElement.className, (document.querySelector('.sum p') || {}).textContent || '']")
    R.ok("[예습 키보드] 단추를 키보드로만 눌러 끝까지 가도 초점이 마친 안내의 상자에 남는다", f[0] == "sum" and f[1].startswith("예습 "), f)
    n.page.keyboard.press("Tab"); time.sleep(0.2)
    R.ok("[예습 키보드] 거기서 Tab을 누르면 읽기 시작 단추로 간다", n.js("document.activeElement.textContent") == "읽기 시작", n.js("document.activeElement.textContent"))
    n.page.keyboard.press("Enter"); time.sleep(1.0)
    R.ok("[예습 키보드] 읽기 시작을 Enter로 누르면 읽기로 간다", n.js("location.hash") == "#/read" and n.js("!!document.querySelector('.half')"), n.js("location.hash"))
    n.close()
    # 움직임
    got = {}
    for label, opts in [("줄임", dict(reduced_motion="reduce")), ("보통", dict(reduced_motion="no-preference"))]:
        n = R.side(env.NEW + "#/prep", f"새 화면(예습, 움직임 {label})", **opts); n.page.wait_for_selector(".prep .flash", timeout=WAIT); time.sleep(1.2)
        got[label] = n.js(FC, '[data-prep="k"]')
        if label == "보통":
            time.sleep(1.2); tl = n.js(BEATS, '[data-prep="k"]')
            most = max(len(g) for _, g in tl); last = max((t for t, g in tl if g), default=0)
            R.ok("[예습 움직임] 답했을 때 한 번에 움직이는 것이 셋을 넘지 않는다", most <= 3 and last <= 1000, f"가장 많을 때 {most}개, 끝난 때 {last}ms, 움직인 것 {sorted({x for _, g in tl for x in g})}")
            steps = []
            for t, g in tl:
                if not steps or steps[-1][1] != g: steps.append((t, g))
            print("      " + " → ".join(f"{t}ms {'+'.join(g) or '없음'}" for t, g in steps[:30]))
        n.close()
    R.ok("[예습 움직임] 줄임: 답하자마자 다음 카드가 다 보인다", got["줄임"]["op"] == 1 and got["줄임"]["running"] == 0, got["줄임"])
    R.ok("[예습 움직임] 보통: 답한 직후에는 다음 카드가 들어오는 중이다", got["보통"]["op"] < 1 and got["보통"]["running"] > 0, got["보통"])

QUIZ = """() => {
  const norm = s => (s == null ? null : s.replace(/\\s+/g, " ").trim()), t = (r, s) => { const n = r.querySelector(s); return n ? norm(n.textContent) : null; };
  const v = document.querySelector(".quiz") || document.querySelector("#view");
  return { lead: t(v, ".lead"), note: [...v.children].filter(c => c.matches("p.note")).map(c => norm(c.textContent)),
    qs: [...v.querySelectorAll(".q")].map(d => { const st = d.querySelector(".sent"), fb = d.querySelector(".fb"), bu = d.querySelector(".built"), lk = d.querySelector(".fb .lk");
      return { meta: t(d, ".meta"), cue: t(d, ".cue"), cueB: [...d.querySelectorAll(".cue b")].map(b => b.textContent),
        sent: st ? { lang: st.lang, text: st.textContent, blank: st.querySelectorAll(".blank").length, marks: [...st.querySelectorAll(".tgt")].map(m => m.textContent) } : null,
        opts: [...d.querySelectorAll(".opt")].map(b => [b.textContent, b.dataset.q, b.dataset.o, ["ko", "right", "wrong"].filter(c => b.classList.contains(c)).join(" "), b.disabled]),
        fb: fb ? { cls: [...fb.classList].sort().join(" "), text: norm(fb.textContent), langs: [...fb.querySelectorAll("[lang]")].map(x => [x.lang, x.textContent]), chip: lk ? lk.dataset.chip : null } : null,
        built: bu ? { cls: [...bu.classList].sort().join(" "), chunks: [...bu.querySelectorAll(".chunk")].map(b => [b.textContent, b.dataset.oi, b.disabled, b.lang]), ph: t(bu, ".ph") } : null,
        pool: d.querySelector(".pool") ? [...d.querySelectorAll(".pool .chunk")].map(b => [b.textContent, b.dataset.oi, b.classList.contains("used"), b.disabled, b.lang]) : null }; }),
    next: v.querySelector(".next") ? { p: t(v, ".next p"), buttons: [...v.querySelectorAll(".next button")].map(b => [b.textContent, b.classList.contains("ghost")]) } : null };
}"""
QCLICK = "([n, sel]) => { const v = document.querySelector('.quiz') || document.querySelector('#view'); v.querySelectorAll('.q')[n].querySelector(sel).click(); }"
QFB = """async ([n, k]) => { const v = document.querySelector('.quiz'); v.querySelectorAll('.q')[n].querySelectorAll('.opt')[k].click(); await new Promise(r => setTimeout(r, 70));
  const c = v.querySelectorAll('.q')[n].querySelector('.fb'); return { op: Math.round(100 * +getComputedStyle(c).opacity) / 100, running: document.getAnimations().length }; }"""

def quiz(R):
    """문제 화면. 같은 경기와 같은 공부 기록이면 예전 화면과 같은 문제가 같은 차례로 나오는지, 답했을 때의 표시와 기록이 같은지 견준다"""
    env = R.env
    def pair(label, qn, qo, seed=None, **kw):
        mk = lambda key: SEED.format(key=key, val=json.dumps(seed)) if seed else None
        n = R.side(env.NEW + qn, f"새 화면(문제, {label})", init=mk("pbw3"), **kw); n.page.wait_for_selector(".quiz .q, .quiz .note", timeout=WAIT); time.sleep(1.2)
        o = R.side(env.OLD + qo, f"예전 화면(문제, {label})", init=mk("pbw2"), **kw); o.page.wait_for_selector("#view .q, #view .note", timeout=WAIT); time.sleep(0.5)
        return n, o
    def state(n, o): return [n.js(QUIZ), n.head(), n.js(MINI)], [o.js(QUIZ), o.head(), o.js(MINI)]
    def tap(n, o, q, sel, settle=0.9):   # 두 화면에서 같은 문제의 같은 것을 누른다
        n.js(QCLICK, [q, sel]); time.sleep(settle); o.js(QCLICK, [q, sel]); time.sleep(0.3)
    def solve(tag, n, o, wrong=()):   # 처음부터 끝까지 푼다. wrong에 든 번호는 틀리게 답한다. 순서 맞추기는 첫째는 맞게, 둘째는 거꾸로 놓는다
        qs = o.js("state.quiz.qs.map(q => q.type === 'order' ? { at: q.at.length } : { answer: q.answer, opts: q.opts })")
        orders = 0
        for i, q in enumerate(qs):
            if "at" in q:
                orders += 1; idx = list(range(q["at"]))
                if orders == 1:   # 둘을 놓았다가 하나를 빼 본 다음 차례대로 놓는다
                    tap(n, o, i, '.pool .chunk[data-oi="1"]', 0.4); tap(n, o, i, '.pool .chunk[data-oi="0"]', 0.4)
                    a, b = state(n, o); R.check(f"[문제 {tag}] {i + 1}번 순서 맞추기: 말 둘을 놓으면", a, b)
                    tap(n, o, i, '.built .chunk[data-oi="1"]', 0.4)
                    a, b = state(n, o); R.check(f"[문제 {tag}] {i + 1}번 순서 맞추기: 놓인 말을 누르면 빠진다", a, b)
                    idx = idx[1:]
                else: idx = idx[::-1]
                for k in idx: tap(n, o, i, f'.pool .chunk[data-oi="{k}"]', 0.35)
                time.sleep(0.6)
            else:
                want = q["answer"] if i not in wrong else next(x for x in q["opts"] if x != q["answer"])
                k = q["opts"].index(want)
                tap(n, o, i, f".opts .opt:nth-child({k + 1})")
            a, b = state(n, o)
            R.check(f"[문제 {tag}] {i + 1}번을 답한 뒤: 문제 전체, 머리, 작은 진도", a, b)
        return qs
    # 영어, 기록이 비어 있을 때
    n, o = pair("영어", "#/quiz", "?lang=en&tab=quiz")
    R.check("[문제 영어] 부르는 주소와 횟수", sorted(n.reqs), sorted(o.reqs))
    a, b = state(n, o)
    R.check("[문제 영어] 처음: 문제의 차례, 문장, 보기의 차례, 머리, 작은 진도", a, b)
    R.check("[문제 영어] 탭과 고른 말이 없을 때의 카드", [n.js(TABS_N), n.card()], [o.js(TABS_O), o.card()])
    kinds = ["순서" if x["pool"] is not None else "빈칸" if x["sent"]["blank"] else "뜻" for x in a[0]["qs"]]
    print("    문제", len(kinds), "개:", kinds, "|", a[0]["note"])
    R.ok("[문제 영어] 세 가지 문제가 다 나오고 다섯째와 마지막이 순서 맞추기다", {"순서", "빈칸", "뜻"} <= set(kinds) and kinds[4] == "순서" and kinds[-1] == "순서", kinds)
    n.shot("quiz-1-first")
    qs = solve("영어", n, o, wrong=(1, 3))
    R.check("[문제 영어] 다 푼 뒤의 공부 기록 (새 pbw3 = 예전 pbw2)", store(n, "pbw3"), store(o, "pbw2"))
    end = n.js(QUIZ)
    R.ok("[문제 영어] 다 풀면 결과와 단추 둘이 나온다", end["next"] is not None and [x[0] for x in end["next"]["buttons"]] == ["기사 읽기", "다른 문제 풀기"] and not end["note"], end["next"])
    print("    결과:", end["next"]["p"] if end["next"] else None)
    n.js("document.querySelector('.quiz .next').scrollIntoView({block:'center'})"); time.sleep(0.3); n.shot("quiz-2-done")
    # 쓰임 더 보기
    first = next(i for i, q in enumerate(qs) if "answer" in q)
    tap(n, o, first, ".fb .lk", 1.6)
    R.check("[문제 영어] 쓰임 더 보기를 누르면 그 말의 카드가 열린다", [n.card(), n.js(QUIZ)], [o.card(), o.js(QUIZ)])
    n.js("window.scrollTo(0, 0)"); time.sleep(0.2); n.shot("quiz-3-card")
    # 다른 문제 풀기: 공부 기록이 바뀌었으니 다른 문제가 나온다
    n.click('.quiz .next [data-quiz="again"]', 1.3); o.click('#view [data-quiz="again"]', 0.6)
    a, b = state(n, o)
    R.check("[문제 영어] 다른 문제 풀기를 누르면 새 문제: 문제 전체, 머리", a, b)
    at = n.js("[location.hash, Math.round(document.querySelector('#tabs').getBoundingClientRect().top)]")
    R.ok("[문제 영어] 다른 문제 풀기를 누르면 탭 줄이 맨 위에 온다", at[0] == "#/quiz" and 0 <= at[1] <= 6, at)
    R.ok("[문제 영어] 새 문제는 처음 것과 다르고 아직 풀지 않았다", [x["meta"] for x in a[0]["qs"]] != [x["meta"] for x in end["qs"]] and all(x["fb"] is None for x in a[0]["qs"]), [x["meta"] for x in a[0]["qs"]][:3])
    study = sum(1 for x in a[0]["qs"] if x["meta"].endswith("공부할 말"))
    R.ok("[문제 영어] 틀린 말이 공부할 말로 먼저 나온다", study >= 2 and all(x["meta"].endswith("공부할 말") for x in a[0]["qs"][:2]), [x["meta"] for x in a[0]["qs"][:4]])
    solve("영어, 둘째 묶음", n, o, wrong=(0,))
    R.check("[문제 영어] 둘째 묶음을 다 푼 뒤의 공부 기록", store(n, "pbw3"), store(o, "pbw2"))
    # 기사 읽기
    n.click('.quiz .next .btn:has-text("기사 읽기")', 1.4); o.click('#view .next [data-tab="recap"]', 0.6)
    at = n.js("[location.hash, Math.round(document.querySelector('#tabs').getBoundingClientRect().top), !!document.querySelector('.recap')]")
    R.ok("[문제 영어] 기사 읽기를 누르면 기사로 가고 탭 줄이 맨 위에 온다", at[0] == "#/recap" and 0 <= at[1] <= 6 and at[2], at)
    R.check("[문제 영어] 문제를 푼 뒤의 기사: 표현의 표시와 안내 글", n.js(RECAP), o.js(RECAP))
    # 탭을 다녀와도 풀던 문제가 그대로다. 언어를 바꾸면 새로 만든다
    n.click('#tabs .tab[href="#/quiz"]', 1.0); o.click('#tabs [data-tab="quiz"]', 0.5)
    a, b = state(n, o); R.check("[문제 영어] 기사에 다녀와도 푼 문제가 그대로다", a, b)
    n.click('.seg button:has-text("스페인어")', 1.3); o.click('[data-setlang="es"]', 0.5)
    a, b = state(n, o); R.check("[문제] 언어를 바꾸면 그 언어의 문제를 새로 만든다", a, b)
    R.ok("[문제] 탭과 언어를 오가는 동안 API를 다시 부르지 않는다", len(n.reqs) == len(o.reqs) == 5, [len(n.reqs), len(o.reqs)])
    keys = o.js("""(() => { const U = LEX.en.units, gu = gameUnits('en'); const inGame = [...gu.entries()].filter(([k, e]) => U[k].ko && e.fit.length).sort((a, b) => b[1].n - a[1].n).map(x => x[0]);
      return { inGame, mods: inGame.filter(k => U[k].c === 'M') }; })()""")
    n.close(); o.close()
    # 공부할 말이 있을 때: 그 말부터 묻고, 꾸미는 말도 공부할 말이면 묻는다
    seed = {"lang": "en", "both": False, "read": [], "known": {"en": keys["inGame"][:5], "es": []}, "study": {"en": keys["inGame"][5:9] + keys["mods"][:2], "es": []}}
    n, o = pair("공부할 말이 있을 때", "#/quiz", "?lang=en&tab=quiz", seed=seed)
    a, b = state(n, o)
    R.check("[문제 공부할 말] 처음: 문제의 차례, 문장, 보기의 차례, 머리", a, b)
    metas = [x["meta"] for x in a[0]["qs"]]
    R.ok("[문제 공부할 말] 공부할 말이 먼저 나온다", metas[0].endswith("공부할 말") and sum(1 for m in metas if m.endswith("공부할 말")) >= 4, metas)
    solve("공부할 말", n, o, wrong=(2,))
    R.check("[문제 공부할 말] 다 푼 뒤의 공부 기록", store(n, "pbw3"), store(o, "pbw2"))
    n.close(); o.close()
    # 읽기 화면의 끝에서 문제로
    n = R.side(env.NEW + "#/read", "새 화면(읽기 끝에서 문제로)"); n.ready()
    o = R.side(env.OLD + "?lang=en&tab=read", "예전 화면(읽기 끝에서 문제로)"); o.ready()
    R.check("[문제] 읽기 화면 맨 끝의 안내와 단추", n.js("(() => { const x = document.querySelector('.col > .next'); return [x.querySelector('p').textContent, [...x.querySelectorAll('button')].map(b => b.textContent)]; })()"),
            o.js("(() => { const x = document.querySelector('#view > .next'); return [x.querySelector('p').textContent, [...x.querySelectorAll('button')].map(b => b.textContent)]; })()"))
    n.click('.col > .next .btn', 1.4); o.click('#view > .next [data-tab="quiz"]', 0.6)
    at = n.js("[location.hash, Math.round(document.querySelector('#tabs').getBoundingClientRect().top)]")
    R.ok("[문제] 읽기 끝의 문제 풀기를 누르면 문제로 가고 탭 줄이 맨 위에 온다", at[0] == "#/quiz" and 0 <= at[1] <= 6, at)
    a, b = state(n, o); R.check("[문제] 읽기 끝에서 넘어온 문제: 문제 전체, 머리", a, b)
    n.close(); o.close()
    # 스페인어
    n, o = pair("스페인어", "?lang=es#/quiz", "?lang=es&tab=quiz")
    a, b = state(n, o)
    R.check("[문제 스페인어] 처음: 문제의 차례, 문장, 보기의 차례, 머리", a, b)
    kinds = ["순서" if x["pool"] is not None else "빈칸" if x["sent"]["blank"] else "뜻" for x in a[0]["qs"]]
    print("    문제", len(kinds), "개:", kinds)
    solve("스페인어", n, o, wrong=(0, 2))
    R.check("[문제 스페인어] 다 푼 뒤의 공부 기록", store(n, "pbw3"), store(o, "pbw2"))
    n.shot("quiz-4-es"); n.close(); o.close()
    # 두 언어 같이 보기: 문제는 공부하는 언어로만 낸다
    n, o = pair("두 언어", "?lang=en&both=1#/quiz", "?lang=en&both=1&tab=quiz")
    a, b = state(n, o); R.check("[문제 두 언어] 처음: 문제 전체, 머리", a, b)
    n.close(); o.close()
    # 좁은 화면
    vp = dict(viewport=(390, 844), device_scale_factor=2)
    n, o = pair("좁은 화면", "#/quiz", "?lang=en&tab=quiz", **vp)
    w = n.js(OVER); R.ok("[문제 좁은 화면] 옆으로 넘치지 않는다", w[0] <= w[1], w)
    R.check("[문제 좁은 화면] 처음: 문제 전체", n.js(QUIZ), o.js(QUIZ))
    n.js("document.querySelector('.quiz .q').scrollIntoView({block:'start'})"); time.sleep(0.3); n.shot("quiz-5-narrow")
    qs = solve("좁은 화면", n, o, wrong=(1,))
    w = n.js(OVER); R.ok("[문제 좁은 화면] 다 푼 뒤에도 옆으로 넘치지 않는다", w[0] <= w[1], w)
    wide = n.js("[...document.querySelectorAll('.quiz .opt, .quiz .chunk, .quiz .fb, .quiz .built')].filter(e => e.getBoundingClientRect().right > innerWidth + 0.5 || e.getBoundingClientRect().left < -0.5).length")
    R.ok("[문제 좁은 화면] 보기, 말, 풀이가 화면 밖으로 나가지 않는다", wide == 0, wide)
    order = next(i for i, q in enumerate(qs) if "at" in q)
    n.js(f"document.querySelectorAll('.quiz .q')[{order}].scrollIntoView({{block:'start'}})"); time.sleep(0.3); n.shot("quiz-6-narrow-order")
    first = next(i for i, q in enumerate(qs) if "answer" in q)
    tap(n, o, first, ".fb .lk", 1.2)
    R.check("[문제 좁은 화면] 쓰임 더 보기를 누르면 카드가 아래에서 올라온다", [n.card(), n.js(SHEET)], [o.card(), o.js(SHEET)])
    n.close(); o.close()
    # 키보드
    n = R.side(env.NEW + "#/quiz", "새 화면(문제, 키보드)"); n.page.wait_for_selector(".quiz .q", timeout=WAIT); time.sleep(1.0)
    n.page.locator(".quiz .q").first.locator(".opt").first.focus(); n.page.keyboard.press("Enter"); time.sleep(0.6)
    x = n.js(QUIZ)["qs"][0]
    R.ok("[문제 키보드] 보기에 초점을 두고 Enter를 누르면 답이 된다", x["fb"] is not None and all(o_[4] for o_ in x["opts"]), x["fb"])
    n.page.keyboard.press("Tab"); time.sleep(0.2)
    f = n.js("[document.activeElement.className, document.activeElement.textContent]")
    R.ok("[문제 키보드] 이어서 Tab을 누르면 그 문제의 쓰임 더 보기로 간다", f == ["lk", "쓰임 더 보기"], f)
    n.page.keyboard.press("Tab"); time.sleep(0.2)
    f = n.js("[document.activeElement.className.split(' ')[0], document.activeElement.dataset.q]")
    R.ok("[문제 키보드] 한 번 더 Tab을 누르면 다음 문제의 첫 보기로 간다", f == ["opt", "1"], f)
    oi = next(i for i, q in enumerate(n.js(QUIZ)["qs"]) if q["pool"] is not None)
    for step in range(12):   # 순서 맞추기를 키보드로만 놓는다
        b = n.page.locator(".quiz .q").nth(oi).locator(".pool .chunk:not(.used)")
        if not b.count(): break
        b.first.focus(); n.page.keyboard.press("Enter"); time.sleep(0.3)
    y = n.js(QUIZ)["qs"][oi]
    R.ok("[문제 키보드] 순서 맞추기도 키보드로 끝까지 놓을 수 있다", y["fb"] is not None and y["pool"] is None, y["fb"])
    n.close()
    # 움직임
    got = {}
    for label, opts in [("줄임", dict(reduced_motion="reduce")), ("보통", dict(reduced_motion="no-preference"))]:
        n = R.side(env.NEW + "#/quiz", f"새 화면(문제, 움직임 {label})", **opts); n.page.wait_for_selector(".quiz .q", timeout=WAIT); time.sleep(1.2)
        got[label] = n.js(QFB, [0, 0])
        if label == "보통":
            time.sleep(1.2); tl = n.js(BEATS, '.quiz .q:nth-of-type(2) .opt')
            most = max(len(g) for _, g in tl); last = max((t for t, g in tl if g), default=0)
            R.ok("[문제 움직임] 답했을 때 한 번에 움직이는 것이 셋을 넘지 않는다", most <= 3 and last <= 1000, f"가장 많을 때 {most}개, 끝난 때 {last}ms, 움직인 것 {sorted({x for _, g in tl for x in g})}")
            steps = []
            for t, g in tl:
                if not steps or steps[-1][1] != g: steps.append((t, g))
            print("      " + " → ".join(f"{t}ms {'+'.join(g) or '없음'}" for t, g in steps[:30]))
        n.close()
    R.ok("[문제 움직임] 줄임: 답하자마자 풀이가 다 보인다", got["줄임"]["op"] == 1 and got["줄임"]["running"] == 0, got["줄임"])
    R.ok("[문제 움직임] 보통: 답한 직후에는 풀이가 떠오르는 중이다", got["보통"]["op"] < 1 and got["보통"]["running"] > 0, got["보통"])

def preview(R):
    """묶은 결과(저장소 밖의 폴더에 묶어 vite preview로 연 것, 4173번)를 예전 화면과 견준다"""
    env = R.env; base = env.PREVIEW
    h = R.side(base, "묶은 화면(첫 화면)", block=True); time.sleep(1.5)
    fonts = h.js("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/\"/g, '') + ' ' + f.weight).filter((v, i, a) => a.indexOf(v) === i).sort()")
    R.ok("묶은 첫 화면: 글꼴 넷이 올라오고 그림 열한 장이 다 보인다", len(fonts) >= 4 and h.js("[...document.images].every(i => i.complete && i.naturalWidth > 0) && document.images.length") == 8 + 3, [fonts, h.js("document.images.length")])
    R.ok("묶은 첫 화면: API를 부르지 않는다", not h.reqs, len(h.reqs)); h.shot("preview-home"); h.close()
    n = R.side(base + "#/read", "묶은 화면(읽기)"); n.ready()
    o = R.side(env.OLD + "?lang=en&tab=read", "예전 화면(묶은 화면과 견주기)"); o.ready()
    R.check("묶은 화면: 부르는 주소와 횟수", sorted(n.reqs), sorted(o.reqs))
    R.check("묶은 화면: 머리", n.head(), o.head())
    R.check("묶은 화면: 전 타석", n.halves(), o.halves())
    for name, sel, hk in TARGETS:
        n.click(sel, 1.9); o.click(sel, 0.5)
        R.check(f"묶은 화면 {name}: 카드", n.card(), o.card())
        R.check(f"묶은 화면 {name}: 뜻풀이 줄", n.gls(n.skey(sel)), o.gls(o.skey(sel)))
    R.check("묶은 화면: 누른 뒤 전 타석과 머리", [n.halves(), n.head()], [o.halves(), o.head()])
    n.shot("preview-read")
    n.click('#tabs .tab[href="#/recap"]', 1.4); o.click('#tabs [data-tab="recap"]', 0.5)
    R.check("묶은 화면: 기사", n.js(RECAP), o.js(RECAP))
    n.shot("preview-recap")
    n.click('#tabs .tab[href="#/prep"]', 1.4); o.click('#tabs [data-tab="prep"]', 0.5)
    R.check("묶은 화면: 예습의 첫 카드와 문형", [n.js(PREP), n.js(PTNS)], [o.js(PREP), o.js(PTNS)])
    n.click('[data-prep="show"]', 0.6); o.click('[data-prep="show"]', 0.4); n.click('[data-prep="k"]', 1.2); o.click('[data-prep="k"]', 0.4)
    R.check("묶은 화면: 예습에서 답한 뒤의 카드, 머리, 공부 기록", [n.js(PREP), n.head(), store(n, "pbw3")], [o.js(PREP), o.head(), store(o, "pbw2")])
    n.shot("preview-prep")
    n.click('#tabs .tab[href="#/quiz"]', 1.4); o.click('#tabs [data-tab="quiz"]', 0.5)
    R.check("묶은 화면: 문제의 차례, 문장, 보기의 차례", n.js(QUIZ), o.js(QUIZ))
    for side, wait in ((n, 1.2), (o, 0.4)): side.js(QCLICK, [0, ".opts .opt:nth-child(2)"]); time.sleep(wait)
    R.check("묶은 화면: 문제에 답한 뒤의 표시, 머리, 공부 기록", [n.js(QUIZ), n.head(), store(n, "pbw3")], [o.js(QUIZ), o.head(), store(o, "pbw2")])
    n.shot("preview-quiz"); n.close(); o.close()

SECTIONS = {"en": en, "es": es, "both": both, "fail": fail, "narrow": narrow, "mid": mid, "keys": keys, "motion": motion, "beats": beats, "pick": pick, "recap": recap, "prep": prep, "quiz": quiz, "preview": preview}

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

class Env: pass

def main():
    ap = argparse.ArgumentParser(description="예전 화면(web/)과 새 화면(app/)을 같은 경기로 견준다. MLB Stats API를 부른다.")
    ap.add_argument("sections", nargs="*", help="돌릴 것. 비우면 preview를 뺀 전부")
    ap.add_argument("--new", default="http://localhost:5173/", help="새 화면의 주소 (npm run dev)")
    ap.add_argument("--preview", default="http://localhost:4173/", help="묶은 화면의 주소 (npm run preview)")
    ap.add_argument("--shots", help="화면 그림을 남길 폴더. 저장소 밖이어야 한다")
    ap.add_argument("--cache", help="받은 응답을 두고 다시 쓸 폴더. 저장소 밖이어야 한다")
    a = ap.parse_args()
    names = a.sections or [k for k in SECTIONS if k != "preview"]
    bad = [n for n in names if n not in SECTIONS]
    if bad: sys.exit(f"모르는 이름: {bad}. 고를 수 있는 것: {list(SECTIONS)}")
    env = Env()
    env.NEW, env.PREVIEW, env.OUT, env.cache, env.real = a.new, a.preview, None, {}, []
    def outside(arg, name):   # 실제 문장이 든 것은 저장소 밖에만 둔다
        d = Path(arg).expanduser().resolve()
        if d == ROOT or ROOT in d.parents: sys.exit(f"실제 문장이 들어갑니다. {name}에는 저장소 밖의 폴더를 주세요.")
        return d
    if a.shots: env.OUT = outside(a.shots, "--shots")
    keep = outside(a.cache, "--cache") if a.cache else None
    if keep:
        keep.mkdir(parents=True, exist_ok=True)
        index = json.loads((keep / "index.json").read_text(encoding="utf-8")) if (keep / "index.json").exists() else {}
        for url, (st, name) in index.items(): env.cache[url] = (st, (keep / name).read_bytes())
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "web")))   # 예전 화면은 여기서 잠깐 띄운다
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    env.OLD = f"http://127.0.0.1:{httpd.server_address[1]}/index.html"
    def handle(route):   # 같은 주소는 한 번만 실제로 부르고, 그 뒤로는 메모리에 둔 것을 돌려준다
        url = route.request.url
        if url not in env.cache:
            r = route.fetch()
            env.cache[url] = (r.status, r.body()); env.real.append(url)
            if keep:
                name = hashlib.sha1(url.encode()).hexdigest()[:16] + ".json"
                (keep / name).write_bytes(env.cache[url][1]); index[url] = [r.status, name]
                (keep / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
        st, body = env.cache[url]
        route.fulfill(status=st, headers={"content-type": "application/json;charset=UTF-8", "access-control-allow-origin": "*"}, body=body)
    env.handle = handle
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        R = Run(browser, env); t0 = time.time()
        try:
            for n in names:
                print(f"[{n}]"); SECTIONS[n](R)
        finally:
            R.close_all(); browser.close(); httpd.shutdown()
    wrong = [r[0] for r in R.results if not r[1]]
    print(f"실제로 부른 주소 {len(env.real)}개, {time.time() - t0:.0f}초. 견준 것 {len(R.results)}개 가운데 맞음 {len(R.results) - len(wrong)}, 틀림 {len(wrong)}")
    for w in wrong: print("  틀림:", w)
    for k, v in R.errs.items():
        v = [x for x in v if "ERR_FAILED" not in x]   # 일부러 막은 요청이 남기는 줄은 뺀다
        if v: print("  콘솔 오류", k, v[:4])
    sys.exit(1 if wrong else 0)

if __name__ == "__main__":
    main()

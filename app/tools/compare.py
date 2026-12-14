"""예전 화면(web/)과 새 화면(app/)을 같은 경기(2026-10-28)로 열어 견준다. 옮긴 계산이 예전과 같은지 보는 점검이다.

    cd app && npm run dev                                     # 다른 터미널에서 먼저 켠다
    uv run --group web python app/tools/compare.py            # 저장소 루트에서. 전부 돌린다 (10분쯤)
    uv run --group web python app/tools/compare.py en keys    # 고른 것만

MLB Stats API를 부른다. 한 번 돌릴 때 주소 다섯 개(그날의 경기 목록 하나, 경기 자료 넷)를 한 번씩이다. 사용자가 시켰을 때만 돌린다.
응답은 이 프로세스의 메모리에 두고 두 화면에 같은 것을 돌려준다. 그래서 화면을 여러 번 열어도 더 부르지 않는다.
--cache에 저장소 밖의 폴더를 주면 받은 응답을 거기에도 두고, 다음에 돌릴 때 그것을 다시 쓴다. 이미 받아 둔 주소는 API를 부르지 않는다.
다른 날짜는 부르지 않는다. pick은 지어낸 경기 목록(팀 이름도 가짜)을 돌려주고 그 경기의 자료는 막는다.
rel은 맞대결에서 줄을 눌렀을 때 부르는 다른 경기를 실제로 부르지 않고 지어낸 응답을 돌려준다. 실제 응답의 꼴은 받아 둔 10월 28일 경기의 응답을
그 줄의 경기인 것처럼 돌려주어 본다(더 부르지 않는다). --rel-real을 주면 처음 두 장면(두 경기, 주소 열 개)만 실제로 받는다. 사용자가 시켰을 때만 준다.
문장은 찍지 않는다. 다른 곳이 있으면 자리와 짧은 값(표현, 상태, 숫자)만 찍는다. 파일로도 쓰지 않는다(--cache와 --shots를 줬을 때만 그 폴더에 쓴다).
--shots에 저장소 밖의 폴더를 주면 화면 그림을 남긴다. 받아 둔 응답과 그림에는 실제 문장이 있으니 저장소 안의 폴더는 받지 않는다.

고르는 이름: en(영어 전 과정과 탭), es(스페인어), both(두 언어 같이 보기), fail(API 실패와 부르지 않는 화면), narrow(좁은 화면),
mid(중간 너비), keys(키보드), motion(움직임 줄이기), beats(한 번에 움직이는 것의 수), pick(날짜와 경기 고르기),
recap(기사 화면), prep(예습 화면), quiz(문제 화면), rel(맞대결 화면),
path(발표에서 누를 길을 올라가 있는 묶음과 새 묶음에서 그대로 눌러 견준다. --live와 --preview가 있어야 한다),
preview(묶은 결과. 이름을 적었을 때만 돈다. app/dist는 올려 둔 묶음이라 건드리지 않고 저장소 밖의 폴더에 묶는다:
`npx vite build --outDir <폴더> --emptyOutDir` 뒤 `npx vite preview --outDir <폴더>`를 켜 둔다)."""
import argparse, functools, hashlib, http.server, json, re, sys, threading, time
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
PORTED = {"recap": ".recap", "prep": ".prep", "quiz": ".quiz", "rel": ".rel"}   # 옮긴 화면과 그 화면의 뿌리. 화면을 옮길 때마다 여기에 더한다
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
        self.errors, self.reqs, self.rels = [], [], []
        if route: self.ctx.route("https://statsapi.mlb.com/**", route)
        elif block: self.ctx.route("https://statsapi.mlb.com/**", lambda route: route.abort())
        else: self.ctx.route("https://statsapi.mlb.com/**", run.env.handle)
        self.page = self.ctx.new_page()
        self.page.on("console", lambda m: self.errors.append("console: " + m.text[:200]) if m.type == "error" else None)
        self.page.on("pageerror", lambda e: self.errors.append("pageerror: " + str(e)[:300]))
        self.page.on("request", lambda r: self.reqs.append(r.url.replace("https://statsapi.mlb.com/api", "")) if "statsapi.mlb.com" in r.url else None)
        self.page.on("request", lambda r: self.rels.append(r.url) if "relations" in r.url.split("/")[-1] else None)   # 맞대결 자료를 언제 읽는지 본다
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
    : el.matches('.chip') ? 'chip:' + el.dataset.chip : el.closest('.flash, .sum') ? 'flash' : el.closest('.quiz') ? 'quiz' : el.closest('#relsent') ? 'scene' : el.closest('.rel') ? 'rel' : el.matches('.rise') ? 'rise:' + [...el.parentElement.children].indexOf(el) : el.matches('.pill') ? 'pill' : el.closest('.line') ? 'cell' : el.closest('.hend') ? 'hend' : 'other:' + el.className;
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

REL = """() => {
  const norm = s => (s == null ? null : s.replace(/\\s+/g, " ").trim()), v = document.querySelector(".rel") || document.querySelector("#view"), t = (r, s) => { const n = r && r.querySelector(s); return n ? norm(n.textContent) : null; };
  const ego = v.querySelector("#ego"), rs = v.querySelector("#relsent"), q = v.querySelector("#relq");
  const unit = u => [u.dataset.id, u.textContent, ["new", "study", "known"].find(c => u.classList.contains(c)), u.dataset.o || "", u.classList.contains("sel"), u.dataset.e || ""];
  const rowOf = li => ({ sel: li.classList.contains("sel"), small: t(li, "small"), kids: [...li.children].filter(c => c.tagName !== "SMALL").map(c => (c.matches(".u") ? ["u", ...unit(c)]
    : c.matches(".pl[data-rel]") ? ["who", c.textContent, c.dataset.rel] : c.matches(".pl[data-e]") ? ["verb", c.textContent, c.dataset.e] : ["name", c.textContent])) });
  const side = cls => { const wrap = [...ego.children].find(c => c.classList.contains(cls)), col = wrap && wrap.querySelector(".side"); return { head: t(wrap, ".sidehead"), empty: t(wrap, ".empty"), rows: col ? [...col.children].map(rowOf) : [] }; };
  const opts = [...v.querySelectorAll("#relnames option")].map(o => o.value);
  return { lead: t(v, ".lead"), notes: [...v.querySelectorAll("p.note")].map(n => norm(n.textContent)), errs: [...v.querySelectorAll(".err")].map(n => norm(n.textContent)), free: v.dataset.free || null,
    pick: q ? { label: t(v, ".relpick label"), ph: q.placeholder, val: q.value, n: opts.length, first: opts.slice(0, 6), last: opts.slice(-3), quick: [...v.querySelectorAll(".quick")].map(b => [b.textContent, b.dataset.rel]) } : null,
    ego: ego ? { me: [t(ego, ".me strong"), t(ego, ".me small")], in: side("in"), out: side("out") } : null,
    sent: rs && rs.querySelector(".relsent") ? { h: t(rs, "h4"), when: t(rs, ".when"), rows: [...rs.querySelectorAll(".rrow")].map(r => { const st = r.querySelector("[data-s]");
      return { kind: t(r, ".kind"), key: st.dataset.s, lang: st.lang, text: st.textContent, units: [...st.querySelectorAll(".u")].map(unit), basics: [...st.querySelectorAll(".b")].map(b => [b.dataset.b, b.textContent]),
        gls: [...r.querySelectorAll(".gls .ge")].map(e => [e.tagName, e.textContent]) }; }) } : null };
}"""
WIRES = "(() => { const e = document.querySelector('#ego'); return e ? { narrow: e.classList.contains('narrow'), rows: e.querySelectorAll('.side li').length, paths: e.querySelectorAll('.wires path.wr').length, sel: e.querySelectorAll('.wires path.wr.sel').length, selRows: e.querySelectorAll('.side li.sel').length } : null; })()"
HEADLESS = "[!!document.querySelector('.ghead'), (document.querySelector('#mini') || {}).textContent || '']"

def rel(R):
    """맞대결 화면. 선수 고르기, 양쪽의 줄(이름, 동사, 종류와 횟수), 선, 줄을 눌렀을 때 받아 오는 문장을 예전 화면과 견준다.
    줄을 누르면 다른 경기를 부른다. 그 경기는 실제로 부르지 않고 여기서 지어낸 응답을 돌려준다. 실제 응답의 꼴은 받아 둔 10월 28일 경기의 응답으로 본다.
    --rel-real을 주면 처음 두 장면(두 경기)만 실제 API로 받는다"""
    env = R.env
    EMPTY = {"known": {"en": [], "es": []}, "study": {"en": [], "es": []}, "read": []}
    def rec(side, key):   # 공부 기록에서 아는 말, 공부할 말, 읽은 회만. 아직 아무것도 적지 않았으면 빈 기록으로 본다
        v = side.js(f"JSON.parse(localStorage.getItem('{key}'))")
        return {k: v[k] for k in EMPTY} if v else EMPTY
    D = json.loads((ROOT / "web" / "relations.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";"))   # 이름, 동사, 횟수, 타석 번호만 든 파일이다
    P, N = D["p"], D["names"]
    LIVE = 849799   # 읽기 화면이 받는 10월 28일 경기
    real, made = [], []   # 실제로 받아도 되는 경기(둘까지)와 지어낸 응답을 돌려준 경기
    def allow(pk):   # --rel-real을 주었을 때만 두 경기까지 실제로 받는다
        if not env.rel_real: return
        if pk not in real: real.append(pk)
        assert len(real) <= 2, "실제 API로는 두 경기까지만"
    def kept(part):   # 읽기 화면이 받아 둔 10월 28일 경기의 응답 가운데 주소에 part가 든 것
        return next((json.loads(body) for url, (st, body) in env.cache.items() if part in url and st == 200), None)
    def lent(url):   # 맞대결만 부르는 주소 둘(영어 기록 문장, 경기 번호로 찾는 일정)을 받아 둔 응답으로 만든다. 꼴은 실제 응답 그대로다
        if "/playByPlay" in url and "language=" not in url:
            feed, es = kept(f"/game/{LIVE}/feed/live"), kept(f"/game/{LIVE}/playByPlay?language=es")
            if not feed or not es: return None
            en = {p["about"]["atBatIndex"]: p for p in feed["liveData"]["plays"]["allPlays"]}; out = json.loads(json.dumps(es))
            for p in out["allPlays"]:
                src = en[p["about"]["atBatIndex"]]["result"]
                p["result"] = {k: src.get(k, v) for k, v in p["result"].items()}
            return out
        if "/schedule" in url:
            day = ((kept("/schedule?sportId=1&date=") or {}).get("dates") or [None])[0]
            return {"dates": [{"date": day["date"], "games": [g for g in day["games"] if g["gamePk"] == LIVE]}]} if day else None
        return None
    def scene_of(pid):   # 10월 28일 경기에서 그 선수가 나온 타석 하나와, 되도록 그 선수를 적은 캡션 하나
        feed, con = kept(f"/game/{LIVE}/feed/live"), kept(f"/game/{LIVE}/content")
        if not feed or not con: return None
        ab = next((p["about"]["atBatIndex"] for p in feed["liveData"]["plays"]["allPlays"] if str(p["matchup"]["pitcher"]["id"]) == pid or str(p["matchup"]["batter"]["id"]) == pid), None)
        items = [x for x in con["highlights"]["highlights"]["items"] if x.get("guid")]; last = N[pid].split()[-1]
        cap = next((x for x in items if last in (x.get("title") or "") and (x.get("description") or "").strip() != (x.get("title") or "").strip()), None) or next((x for x in items if last in (x.get("title") or "")), None) or (items[0] if items else None)
        return (ab, cap["guid"][:8]) if ab is not None and cap else None
    def aim(side, pid, e, pk, ab, g8):   # 화면이 읽어 둔 자료에서 줄 하나가 가리키는 장면만 바꾼다. 파일은 그대로다
        side.js(f"(() => {{ const x = window.RELATIONS.p[{json.dumps(pid)}][{json.dumps('ie' if e[0] == 'i' else 'oe')}][{int(e[1:])}]; x[3] = {pk}; x[4] = {ab}; x[5] = {json.dumps(g8)}; }})()")
    def fake(pk, url):   # 지어낸 응답. 문장은 그 경기에서 이 자료가 가리키는 타석마다 한 줄씩이고, 선수 이름은 relations.js의 것이다
        hits = [(pid, x, d) for pid, p in P.items() for d in ("ie", "oe") for x in p[d] if x[3] == pk]
        if "/playByPlay" in url:
            es = "language=es" in url; plays = {}
            for pid, x, d in hits:
                a, b = (N[str(x[0])], N[pid]) if d == "ie" else (N[pid], N[str(x[0])])
                plays[x[4]] = {"result": {"description": (f"{b} se poncha tirándole. {a} lanza." if es else f"{b} strikes out swinging. {a} pitches.")}, "about": {"atBatIndex": x[4], "inning": 3, "isTopInning": x[4] % 2 == 0}}
            return {"allPlays": list(plays.values())}
        if "/content" in url:
            es = "language=es" in url; items = {}
            for pid, x, d in hits:
                a, b = (N[str(x[0])], N[pid]) if d == "ie" else (N[pid], N[str(x[0])])
                items[x[5]] = {"id": "made-" + x[5], "guid": x[5] + "-0000-0000", "title": (f"{a} poncha a {b}" if es else f"{a} strikes out {b}"), "description": (f"{a} poncha a {b} en la tercera entrada" if es else f"{a} strikes out {b} swinging in the 3rd inning")}
            return {"highlights": {"highlights": {"items": list(items.values())}}}
        return {"dates": [{"date": "2026-07-04", "games": [{"gamePk": pk, "teams": {"away": {"team": {"name": "Away Made"}}, "home": {"team": {"name": "Home Made"}}}}]}]}
    def mock(route):
        url = route.request.url; m = re.search(r"/game/(\d+)/|gamePk=(\d+)", url)
        pk = int(m.group(1) or m.group(2)) if m else None
        if pk == LIVE and ("gamePk=" in url or ("/playByPlay" in url and "language=" not in url)):
            body = lent(url)
            if body is not None: return route.fulfill(status=200, headers={"content-type": "application/json;charset=UTF-8", "access-control-allow-origin": "*"}, body=json.dumps(body, ensure_ascii=False))
        if pk is None or pk == LIVE or pk in real: return env.handle(route)
        if pk not in made: made.append(pk)
        route.fulfill(status=200, headers={"content-type": "application/json;charset=UTF-8", "access-control-allow-origin": "*"}, body=json.dumps(fake(pk, url)))
    def wait_rel(side): side.page.wait_for_selector("#ego", timeout=WAIT); side.page.wait_for_timeout(700)
    def view(n, o): return [n.js(REL), n.card(), n.js(HEADLESS)], [o.js(REL), o.card(), o.js(HEADLESS)]
    def both_click(n, o, sel, settle=1.3, scene=False):   # scene: 줄을 눌렀을 때. 그 장면의 문장(또는 못 받았다는 안내)이 나올 때까지 기다린다
        for side, wait in ((n, settle), (o, 0.7)):
            loc = side.page.locator(sel).first; loc.scroll_into_view_if_needed(); loc.click()
            if scene: side.page.wait_for_selector("#relsent .relsent, #relsent .err", timeout=WAIT)
            side.page.wait_for_timeout(int(wait * 1000))   # time.sleep으로는 응답을 돌려주는 쪽이 돌지 않는다
    def edge_pk(pid, e): return P[pid]["ie" if e[0] == "i" else "oe"][int(e[1:])][3]
    def wires(tag, n, want_sel):
        w = n.js(WIRES)
        R.ok(f"[맞대결 {tag}] 선: 줄마다 하나씩 긋고 고른 줄의 선만 굵다", w and not w["narrow"] and w["paths"] == w["rows"] and w["sel"] == w["selRows"] == want_sel, w)
    # 읽기에서 탭을 눌러 들어온다. 보고 있던 경기에 나온 선수가 가운데에 선다
    n = R.side(env.NEW + "#/read", "새 화면(맞대결)", route=mock); n.ready()
    o = R.side(env.OLD + "?lang=en&tab=read", "예전 화면(맞대결)", route=mock); o.ready()
    R.ok("[맞대결] 읽기 화면에서는 맞대결 자료를 읽지 않는다", not n.rels, n.rels)
    s0 = rec(n, "pbw3")
    n.page.click('#tabs .tab[href="#/rel"]'); o.page.click('#tabs [data-tab="rel"]'); wait_rel(n); wait_rel(o)
    R.ok("[맞대결] 맞대결 화면을 처음 열 때 자료 파일을 한 번 읽는다", len(n.rels) == 1 and len(o.rels) == 1, [u.split("/")[-1].split("?")[0] for u in n.rels + o.rels])
    R.check("[맞대결] 탭을 누른 뒤 부른 주소와 횟수 (더 부르지 않는다)", sorted(n.reqs), sorted(o.reqs))
    a, b = view(n, o)
    R.check("[맞대결 영어] 처음: 안내, 선수 고르기, 가운데 선수, 양쪽의 줄, 카드, 감춘 머리", a, b)
    me = o.js("String(state.relId)")
    R.ok("[맞대결 영어] 보고 있던 경기에 나온 선수가 가운데에 선다", me in P and a[0]["ego"]["me"][0] == N[me] and a[2] == [False, ""], [a[0]["ego"]["me"], a[2]])
    R.check("[맞대결 영어] 탭", n.js(TABS_N), o.js(TABS_O))
    print("    가운데:", a[0]["ego"]["me"], "| 왼쪽", len(a[0]["ego"]["in"]["rows"]), "줄, 오른쪽", len(a[0]["ego"]["out"]["rows"]), "줄 | 찾는 목록", a[0]["pick"]["n"], "명 | 바로 고르는 단추", [x[0] for x in a[0]["pick"]["quick"]])
    wires("영어", n, 0); n.shot("rel-1-first")
    # 실제 응답의 꼴: 줄 하나가 10월 28일 경기의 장면을 가리키게 하고 누른다. 받아 둔 응답을 돌려주므로 더 부르지 않는다
    sc = scene_of(me); e0 = "i0" if a[0]["ego"]["in"]["rows"] else "o0"
    if R.ok("[맞대결 실제 응답] 받아 둔 10월 28일 경기에 그 선수의 타석과 캡션이 있다", sc is not None, sc):
        before = len(env.real)
        for side in (n, o): aim(side, me, e0, LIVE, sc[0], sc[1])
        bn, bo = len(n.reqs), len(o.reqs)
        both_click(n, o, f'.side [data-e="{e0}"]', 2.2, scene=True)
        R.check("[맞대결 실제 응답] 줄을 누르면 부르는 주소와 횟수 (그 경기의 주소 다섯 개)", sorted(n.reqs[bn:]), sorted(o.reqs[bo:]))
        R.ok("[맞대결 실제 응답] 주소 다섯 개를 한 번씩 부른다", len(n.reqs[bn:]) == 5 and len(set(n.reqs[bn:])) == 5 and all(str(LIVE) in u for u in n.reqs[bn:]), [u.split("?")[0] for u in n.reqs[bn:]])
        x, y = view(n, o)
        R.check("[맞대결 실제 응답] 고른 줄, 카드, 그 장면의 기록 문장과 캡션", x, y)
        rows = x[0]["sent"]["rows"] if x[0]["sent"] else []
        R.ok("[맞대결 실제 응답] 기록 문장과 캡션이 나오고 날짜와 회, 두 팀이 붙는다", [r["kind"] for r in rows][:2] == ["기록 문장", "캡션"] and "2026-10-28" in x[0]["sent"]["when"] and "회" in x[0]["sent"]["when"] and " 대 " in x[0]["sent"]["when"],
             [[r["kind"] for r in rows], sum(len(r["units"]) for r in rows), "표현"])
        wires("실제 응답", n, 1); n.shot("rel-real-shape")
        n.js("document.querySelector('#relsent').scrollIntoView({ block: 'end' })"); n.page.wait_for_timeout(300); n.shot("rel-real-scene"); n.js("window.scrollTo(0, 0)")
        if R.ok("[맞대결 실제 응답] 문장에 누를 말이 있다", n.page.locator("#relsent .u").count() > 0 and n.page.locator("#relsent .u").count() == o.page.locator("#relsent .u").count(), n.page.locator("#relsent .u").count()):
            both_click(n, o, "#relsent .u", 1.6)
            x, y = view(n, o); R.check("[맞대결 실제 응답] 문장 속의 말을 누르면 뜻풀이 줄과 카드", x, y)
            R.ok("[맞대결 실제 응답] 뜻풀이 줄이 붙고 공부 기록은 그대로다", any(r["gls"] for r in x[0]["sent"]["rows"]) and rec(n, "pbw3") == s0 and rec(o, "pbw2") == s0, [r["gls"] for r in x[0]["sent"]["rows"] if r["gls"]][:1])
        n.page.click("#both"); o.page.click("#both"); n.page.wait_for_timeout(1100); o.page.wait_for_timeout(600)
        x, y = view(n, o); R.check("[맞대결 실제 응답] 두 언어 같이 보기를 켜면 스페인어 기록 문장과 캡션이 붙는다", x, y)
        R.ok("[맞대결 실제 응답] 스페인어 줄이 붙는다", any(r["lang"] == "es" for r in x[0]["sent"]["rows"]), [(r["kind"], r["lang"]) for r in x[0]["sent"]["rows"]])
        n.js("document.querySelector('#relsent').scrollIntoView({ block: 'end' })"); n.page.wait_for_timeout(300); n.shot("rel-real-scene-both"); n.js("window.scrollTo(0, 0)")
        n.page.click("#both"); o.page.click("#both"); n.page.wait_for_timeout(900); o.page.wait_for_timeout(500)
        R.ok("[맞대결 실제 응답] 그동안 API를 실제로 더 부르지 않는다", len(env.real) == before and len(n.reqs) == bn + 5 and len(o.reqs) == bo + 5, [len(env.real) - before, len(n.reqs) - bn, len(o.reqs) - bo])
    # 바로 고르는 단추
    both_click(n, o, '.quick[data-rel="660271"]')
    a, b = view(n, o); R.check("[맞대결 영어] 바로 고르는 단추를 누르면 그 선수가 가운데로 온다", a, b)
    wires("영어, 선수를 바꾼 뒤", n, 0)
    # 동사를 누른다: 줄이 골라지고 카드가 열리고 그 장면의 문장을 받아 온다 (실제 API, 첫째 경기)
    pk1 = edge_pk("660271", "i0"); allow(pk1); bn, bo = len(n.reqs), len(o.reqs)
    both_click(n, o, '.side [data-e="i0"]', 2.6, scene=True)
    R.check("[맞대결 영어] 동사를 누르면 부르는 주소와 횟수 (그 경기의 주소 다섯 개)", sorted(n.reqs[bn:]), sorted(o.reqs[bo:]))
    R.ok("[맞대결 영어] 그 경기의 주소 다섯 개를 한 번씩 부른다", len(n.reqs[bn:]) == 5 and all(str(pk1) in u for u in n.reqs[bn:]), [u.split("?")[0] for u in n.reqs[bn:]])
    a, b = view(n, o)
    R.check("[맞대결 영어] 동사를 누른 뒤: 고른 줄, 카드, 그 장면의 기록 문장과 캡션", a, b)
    R.ok("[맞대결 영어] 문장이 나오고 카드가 열린다", a[0]["sent"] is not None and len(a[0]["sent"]["rows"]) >= 1 and a[1]["idle"] is False, [a[0]["sent"]["h"] if a[0]["sent"] else None, len(a[0]["sent"]["rows"]) if a[0]["sent"] else 0])
    print("    장면:", a[0]["sent"]["h"], "|", a[0]["sent"]["when"][:60], "| 줄", [r["kind"] for r in a[0]["sent"]["rows"]])
    wires("영어, 줄을 고른 뒤", n, 1); n.shot("rel-2-edge")
    R.check("[맞대결 영어] 줄을 눌러도 공부 기록은 그대로다 (새 pbw3 = 예전 pbw2)", rec(n, "pbw3"), rec(o, "pbw2"))
    R.ok("[맞대결 영어] 공부 기록이 들어올 때와 같다", rec(n, "pbw3") == s0, "")
    # 받아 온 문장 속의 말을 누른다: 뜻풀이 줄과 카드는 나오지만 공부 기록에는 넣지 않는다
    if R.ok("[맞대결 영어] 받아 온 문장에 누를 말이 있다", n.page.locator("#relsent .u").count() > 0 and n.page.locator("#relsent .u").count() == o.page.locator("#relsent .u").count(), n.page.locator("#relsent .u").count()):
        both_click(n, o, "#relsent .u", 1.6)
        a, b = view(n, o); R.check("[맞대결 영어] 문장 속의 말을 누르면 뜻풀이 줄과 카드", a, b)
        R.ok("[맞대결 영어] 문장 속의 말을 눌러도 공부 기록은 그대로다", rec(n, "pbw3") == s0 and rec(o, "pbw2") == s0, "")
    # 같은 줄을 다시 눌러도, 탭을 다녀와도 그 경기를 다시 부르지 않는다
    bn, bo = len(n.reqs), len(o.reqs)
    both_click(n, o, '.side [data-e="i0"]', 1.2, scene=True)
    n.page.click('#tabs .tab[href="#/read"]'); o.page.click('#tabs [data-tab="read"]'); n.page.wait_for_timeout(900); o.page.wait_for_timeout(400)
    R.check("[맞대결 영어] 읽기로 돌아가면 머리와 작은 진도가 다시 보인다", [n.head(), n.js(MINI)], [o.head(), o.js(MINI)])
    n.page.click('#tabs .tab[href="#/rel"]'); o.page.click('#tabs [data-tab="rel"]'); wait_rel(n); wait_rel(o); n.page.wait_for_timeout(700)
    a, b = view(n, o); R.check("[맞대결 영어] 다녀와도 가운데 선수, 고른 줄, 문장이 그대로다", a, b)
    R.ok("[맞대결 영어] 받아 둔 경기는 다시 부르지 않는다", len(n.reqs) == bn and len(o.reqs) == bo and len(n.rels) == 1, [len(n.reqs) - bn, len(o.reqs) - bo, len(n.rels)])
    # 이름을 누른다: 그 선수가 가운데로 온다
    nm = n.js("(document.querySelector('.side .pl[data-rel]') || { dataset: {} }).dataset.rel || null")
    if R.ok("[맞대결 영어] 줄에 누를 수 있는 이름이 있다", bool(nm), nm):
        both_click(n, o, f'.side .pl[data-rel="{nm}"]')
        a, b = view(n, o); R.check("[맞대결 영어] 이름을 누르면 그 선수가 가운데로 오고 고른 줄과 문장은 사라진다", a, b)
        R.ok("[맞대결 영어] 가운데가 누른 선수다", a[0]["ego"]["me"][0] == N[nm] and a[0]["sent"] is None, a[0]["ego"]["me"])
    # 둘째 경기 (실제 API): Aaron Judge가 한 일의 첫 줄
    both_click(n, o, '.quick[data-rel="592450"]')
    pk2 = edge_pk("592450", "o0"); allow(pk2); bn, bo = len(n.reqs), len(o.reqs)
    both_click(n, o, '.side [data-e="o0"]', 2.6, scene=True)
    R.check("[맞대결 영어] 다른 선수의 줄: 부르는 주소와 횟수", sorted(n.reqs[bn:]), sorted(o.reqs[bo:]))
    a, b = view(n, o); R.check("[맞대결 영어] 다른 선수의 줄: 고른 줄, 카드, 문장", a, b)
    print("    장면:", a[0]["sent"]["h"] if a[0]["sent"] else None, "| 줄", [r["kind"] for r in a[0]["sent"]["rows"]] if a[0]["sent"] else [])
    # 두 언어 같이 보기를 켜면 다른 언어의 문장도 붙는다. 언어를 바꾸면 동사가 스페인어 꼴로 바뀐다
    n.page.click("#both"); o.page.click("#both"); n.page.wait_for_timeout(1100); o.page.wait_for_timeout(600)
    a, b = view(n, o); R.check("[맞대결] 두 언어 같이 보기를 켜면 문장에 다른 언어가 붙는다", a, b)
    n.page.click('.seg button:has-text("스페인어")'); o.page.click('[data-setlang="es"]'); n.page.wait_for_timeout(1300); o.page.wait_for_timeout(600)
    a, b = view(n, o); R.check("[맞대결] 스페인어로 바꾸면 동사가 스페인어 꼴로 바뀐다", a, b)
    R.ok("[맞대결] 언어와 두 언어를 바꾸는 동안 더 부르지 않는다", len(n.reqs) == bn + 5 and len(o.reqs) == bo + 5, [len(n.reqs) - bn, len(o.reqs) - bo])
    n.shot("rel-3-es-both")
    # 스페인어에서 다른 줄들 (지어낸 응답). 사전에 없는 동사는 단추로 보인다
    n.page.click("#both"); o.page.click("#both"); n.page.wait_for_timeout(700); o.page.wait_for_timeout(400)
    for e in ("i0", "i1", "o1"):
        if not n.page.locator(f'.side [data-e="{e}"]').count(): continue
        bn, bo = len(n.reqs), len(o.reqs)
        both_click(n, o, f'.side [data-e="{e}"]', 1.8, scene=True)
        R.check(f"[맞대결 스페인어] {e} 줄: 부르는 주소와 횟수", sorted(n.reqs[bn:]), sorted(o.reqs[bo:]))
        a, b = view(n, o); R.check(f"[맞대결 스페인어] {e} 줄: 고른 줄, 카드, 문장", a, b)
    if n.page.locator("#relsent .b").count():
        both_click(n, o, "#relsent .b", 0.8)
        a, b = view(n, o); R.check("[맞대결 스페인어] 문장 속의 기초 낱말을 누르면 뜻풀이 줄", a, b)
    R.check("[맞대결] 끝까지 공부 기록은 그대로다", rec(n, "pbw3"), rec(o, "pbw2"))
    R.ok("[맞대결] 공부 기록이 들어올 때와 같다 (언어 설정만 빼고)", rec(n, "pbw3") == s0, "")
    # 선수 찾기
    for side in (n, o): side.page.fill("#relq", "tarik skubal"); side.page.wait_for_timeout(900)
    a, b = view(n, o); R.check("[맞대결] 찾는 칸에 이름을 적으면 그 선수가 가운데로 온다", a, b)
    R.ok("[맞대결] 찾은 선수가 가운데에 서고 칸은 비워진다", a[0]["ego"]["me"][0] == "Tarik Skubal" and a[0]["pick"]["val"] == "", [a[0]["ego"]["me"][0], a[0]["pick"]["val"]])
    for side in (n, o): side.page.fill("#relq", "nobody at all"); side.page.keyboard.press("Tab"); side.page.wait_for_timeout(500)
    pn, po = n.js(REL)["pick"], o.js(REL)["pick"]
    R.check("[맞대결] 목록에 없는 이름을 적고 나가면 칸을 비우고 안내한다", [pn["ph"], pn["val"]], [po["ph"], po["val"]])
    n.close(); o.close()
    # 바로 열기: ?tab=rel&player=
    q = "?lang=en&tab=rel&player=673490"
    n = R.side(env.NEW + q, "새 화면(맞대결 바로 열기)", route=mock); o = R.side(env.OLD + q, "예전 화면(맞대결 바로 열기)", route=mock); wait_rel(n); wait_rel(o); n.page.wait_for_timeout(1200); o.page.wait_for_timeout(800)
    R.check("[맞대결 바로 열기] 부르는 주소와 횟수", sorted(n.reqs), sorted(o.reqs))
    a, b = view(n, o); R.check("[맞대결 바로 열기] ?tab=rel&player=로 열면 그 선수가 가운데에 선다", a, b)
    R.ok("[맞대결 바로 열기] 주소가 #/rel이고 가운데가 그 선수다", n.js("location.hash") == "#/rel" and a[0]["ego"]["me"][0] == N["673490"], [n.js("location.hash"), a[0]["ego"]["me"]])
    n.close(); o.close()
    # 가운데에 세울 수 없는 선수. API를 막아 두면 두 화면 모두 그 뒤로 다시 그리지 않는다
    out = next(k for k in N if k not in P)
    q = f"?lang=en&tab=rel&player={out}"
    n = R.side(env.NEW + q, "새 화면(세울 수 없는 선수)", block=True); o = R.side(env.OLD + q, "예전 화면(세울 수 없는 선수)", block=True); wait_rel(n); wait_rel(o)
    a, b = n.js(REL), o.js(REL)
    R.check("[맞대결] 가운데에 세울 수 없는 선수면 안내하고 다른 선수를 세운다", a, b)
    R.ok("[맞대결] 그 선수의 이름으로 안내한다", len(a["errs"]) == 1 and a["errs"][0].startswith(N[out] + "는 "), a["errs"])
    # 그때 줄을 누르면 받지 못했다고 알린다 (API가 막혀 있다)
    both_click(n, o, '.side [data-e]', 1.2, scene=True)
    a, b = n.js(REL), o.js(REL)
    R.check("[맞대결] 문장을 받지 못하면 그 자리에 알린다", [x.split(" (")[0] + x.split("). ")[-1] for x in a["errs"]], [x.split(" (")[0] + x.split("). ")[-1] for x in b["errs"]])
    print("    안내:", [x[:24] for x in a["errs"]])
    n.close(); o.close()
    # 자료 파일을 찾지 못했을 때
    q = "?lang=en&tab=rel&rel=nothing-here.js"
    n = R.side(env.NEW + q, "새 화면(자료 없음)", block=True); o = R.side(env.OLD + q, "예전 화면(자료 없음)", block=True); n.page.wait_for_timeout(2500); o.page.wait_for_timeout(1500)
    a, b = n.js(REL), o.js(REL)
    R.check("[맞대결] 자료 파일을 찾지 못하면 알린다 (안내의 첫 문장)", [x.split(". ")[0] for x in a["notes"]], [x.split(". ")[0] for x in b["notes"]])
    print("    안내:", a["notes"], "| 예전:", b["notes"])
    n.close(); o.close()
    # 스페인어로 바로 열기
    q = "?lang=es&tab=rel&player=660271"
    n = R.side(env.NEW + q, "새 화면(맞대결 스페인어)", route=mock); o = R.side(env.OLD + q, "예전 화면(맞대결 스페인어)", route=mock); wait_rel(n); wait_rel(o); n.page.wait_for_timeout(1200); o.page.wait_for_timeout(800)
    a, b = view(n, o); R.check("[맞대결 스페인어] 처음: 동사의 꼴, 위의 요약, 양쪽의 줄", a, b)
    kinds = sorted({k[0] for sd in ("in", "out") for r in a[0]["ego"][sd]["rows"] for k in r["kids"]})
    print("    줄의 조각:", kinds, "| 왼쪽 요약:", a[0]["ego"]["in"]["head"][:60])
    n.close(); o.close()
    # 좁은 화면: 선 없이 목록으로
    vp = dict(viewport=(390, 844), device_scale_factor=2)
    q = "?lang=en&tab=rel&player=660271"
    n = R.side(env.NEW + q, "새 화면(맞대결 좁은 화면)", route=mock, **vp); o = R.side(env.OLD + q, "예전 화면(맞대결 좁은 화면)", route=mock, **vp); wait_rel(n); wait_rel(o); n.page.wait_for_timeout(1200); o.page.wait_for_timeout(800)
    w = n.js(OVER); R.ok("[맞대결 좁은 화면] 옆으로 넘치지 않는다", w[0] <= w[1], w)
    R.check("[맞대결 좁은 화면] 처음: 선수 고르기, 가운데 선수, 양쪽의 줄", n.js(REL), o.js(REL))
    wn, wo = n.js(WIRES), o.js(WIRES)
    R.ok("[맞대결 좁은 화면] 선 없이 목록으로만 보인다 (예전 화면도 그렇다)", wn["narrow"] and wn["paths"] == 0 and wo["narrow"] and wo["paths"] == 0, [wn, wo])
    n.js("document.querySelector('#ego').scrollIntoView({block:'start'})"); n.page.wait_for_timeout(300); n.shot("rel-4-narrow")
    both_click(n, o, '.side [data-e="i0"]', 1.8, scene=True)
    R.check("[맞대결 좁은 화면] 줄을 누르면 문장이 나오고 카드가 올라온다", [n.js(REL), n.card(), n.js(SHEET)], [o.js(REL), o.card(), o.js(SHEET)])
    w = n.js(OVER); R.ok("[맞대결 좁은 화면] 누른 뒤에도 옆으로 넘치지 않는다", w[0] <= w[1], w)
    n.close(); o.close()
    # 키보드
    n = R.side(env.NEW + "?lang=en&tab=rel&player=660271", "새 화면(맞대결 키보드)", route=mock); wait_rel(n); n.page.wait_for_timeout(1000)
    n.page.locator('.side [data-e="o0"]').focus(); n.page.keyboard.press("Enter"); n.page.wait_for_timeout(1500)
    x = n.js(REL)
    R.ok("[맞대결 키보드] 동사에 초점을 두고 Enter를 누르면 그 줄이 골라지고 문장이 나온다", x["sent"] is not None and any(r["sel"] for r in x["ego"]["out"]["rows"]), x["sent"]["h"] if x["sent"] else None)
    n.page.locator('.side .pl[data-rel]').first.focus(); who = n.js("document.activeElement.textContent"); n.page.keyboard.press("Enter"); n.page.wait_for_timeout(900)
    R.ok("[맞대결 키보드] 이름에 초점을 두고 Enter를 누르면 그 선수가 가운데로 온다", n.js(REL)["ego"]["me"][0] == who, who)
    at = n.js("[document.activeElement.className, getComputedStyle(document.activeElement).outlineStyle]")
    R.ok("[맞대결 키보드] 그때 초점이 가운데 선수로 옮겨 가고 테두리가 보인다", at[0] == "me" and at[1] != "none", at)
    n.page.keyboard.press("Tab"); nxt = n.js("[document.activeElement.closest('.side.out') !== null, document.activeElement.dataset.e || document.activeElement.dataset.rel || '']")
    R.ok("[맞대결 키보드] 거기서 Tab을 누르면 오른쪽 첫 줄로 간다", nxt[0] and nxt[1] != "", nxt)
    n.page.fill("#relq", "aaron judge"); n.page.wait_for_timeout(900)
    R.ok("[맞대결 키보드] 이름을 적어 찾은 뒤에도 초점이 찾는 칸에 남고 칸은 비워진다", n.js(REL)["ego"]["me"][0] == "Aaron Judge" and n.js("[document.activeElement.id, document.activeElement.value]") == ["relq", ""], n.js("[document.activeElement.id, document.activeElement.value]"))
    n.page.locator('.side [data-e="i0"]').focus(); n.page.keyboard.press("ArrowRight"); n.page.wait_for_timeout(200)
    mv = n.js("[document.activeElement.matches('.u'), document.activeElement.dataset.e || '']")
    R.ok("[맞대결 키보드] 동사에서 오른쪽 화살표를 누르면 다음 동사로 간다", mv[0] and mv[1] == "i1", mv)
    n.close()
    # 움직임
    got = {}
    for label, opts in [("줄임", dict(reduced_motion="reduce")), ("보통", dict(reduced_motion="no-preference"))]:
        n = R.side(env.NEW + "?lang=en&tab=rel&player=660271", f"새 화면(맞대결, 움직임 {label})", route=mock, **opts); wait_rel(n); n.page.wait_for_timeout(1200)
        got[label] = n.js("""async () => { document.querySelector('.quick[data-rel="592450"]').click(); await new Promise(r => setTimeout(r, 80));
          return { op: Math.round(100 * +getComputedStyle(document.querySelector('#ego')).opacity) / 100, running: document.getAnimations().length, paths: document.querySelectorAll('.wires path.wr').length }; }""")
        if label == "보통":
            n.page.click('#tabs .tab[href="#/read"]'); n.page.wait_for_timeout(900); tl = n.js(BEATS, '#tabs .tab[href="#/rel"]')
            most = max(len(g) for _, g in tl); last = max((t for t, g in tl if g), default=0)
            R.ok("[맞대결 움직임] 맞대결로 옮길 때 한 번에 움직이는 것이 셋을 넘지 않는다", most <= 3 and last <= 1200, f"가장 많을 때 {most}개, 끝난 때 {last}ms, 움직인 것 {sorted({x for _, g in tl for x in g})}")
            n.page.wait_for_timeout(600); tl = n.js(BEATS, '.side [data-e="i0"]')
            most = max(len(g) for _, g in tl); own = max((t for t, g in tl if any(not x.startswith("chip:") for x in g)), default=0); last = max((t for t, g in tl if g), default=0)
            R.ok("[맞대결 움직임] 줄을 눌렀을 때 한 번에 움직이는 것이 셋을 넘지 않는다", most <= 3 and own <= 900, f"가장 많을 때 {most}개, 줄과 카드와 막대가 끝난 때 {own}ms, 카드의 관련 표현까지 끝난 때 {last}ms, 움직인 것 {sorted({x.split(':')[0] for _, g in tl for x in g})}")
            steps = []
            for t, g in tl:
                if not steps or steps[-1][1] != g: steps.append((t, g))
            print("      " + " → ".join(f"{t}ms {'+'.join(g) or '없음'}" for t, g in steps[:30]))
        n.close()
    R.ok("[맞대결 움직임] 줄임: 선수를 바꾸자마자 다 보인다", got["줄임"]["op"] == 1 and got["줄임"]["running"] == 0 and got["줄임"]["paths"] > 0, got["줄임"])
    R.ok("[맞대결 움직임] 보통: 선수를 바꾼 직후에는 나타나는 중이고 선은 이미 그어져 있다", got["보통"]["op"] < 1 and got["보통"]["running"] > 0 and got["보통"]["paths"] > 0, got["보통"])
    print(f"    실제로 받아도 되는 경기 {len(real)}개 {real}, 지어낸 응답을 돌려준 경기 {len(made)}개")

HOME = """() => {
  const norm = s => s.replace(/\\s+/g, " ").trim(), m = document.querySelector("main.home").cloneNode(true);
  m.querySelectorAll(".check b").forEach(b => b.remove());   // 점검표의 표시와 그 아래 한 줄은 달라도 된다
  const chk = m.querySelector(".check"); if (chk && chk.nextElementSibling && chk.nextElementSibling.matches("p.lead")) chk.nextElementSibling.remove();
  return { secs: [...m.children].map(x => norm(x.textContent)), cards: [...m.querySelectorAll(".four > li")].map(li => norm(li.textContent)),
    links: [...m.querySelectorAll("a, button")].map(e => [e.tagName, norm(e.textContent), e.getAttribute("href") || ""]), imgs: m.querySelectorAll("img").length, top: norm(document.querySelector("header") ? document.querySelector("header").textContent : "") };
}"""
FLIP = "[...document.querySelectorAll('.four .flip')].map(b => [b.getAttribute('aria-pressed'), b.querySelector('.back').getAttribute('aria-hidden'), b.querySelector('.back').textContent.replace(/\\s+/g, ' ').trim()])"
SPOT = "(() => { const u = document.querySelector('.u.sel'), s = u && u.closest('[data-s]'); return { word: u ? [u.dataset.id, u.textContent, u.className] : null, gls: s && s.parentElement.querySelector('.gls') ? s.parentElement.querySelector('.gls').textContent.replace(/\\s+/g, ' ').trim() : null }; })()"

def path(R):
    """발표에서 누를 길(03 보고서 2절의 1번부터 9번)을 지금 올라가 있는 묶음(--live)과 새로 묶은 것(--preview)에서 그대로 눌러 견준다.
    두 쪽 다 새 화면이다. 달라도 되는 것은 탭의 "옮기는 중" 딱지, 첫 화면 점검표의 표시와 그 아래 한 줄, 읽기 화면 맨 끝의 안내 자리뿐이라 그것들은 견주지 않는다"""
    env = R.env
    if not env.LIVE: print("    --live(올라가 있는 묶음을 연 주소)를 주지 않아 건너뜁니다"); return
    a = R.side(env.PREVIEW, "새 묶음(발표의 길)"); b = R.side(env.LIVE, "올라가 있는 묶음(발표의 길)")
    for x in (a, b): x.page.wait_for_selector("main.home .four", timeout=WAIT); x.page.wait_for_timeout(1800)
    R.check("[발표의 길 1~3] 첫 화면의 글, 카드 넷, 단추와 가는 곳, 그림의 수", a.js(HOME), b.js(HOME))
    for x in (a, b): x.page.locator(".four .flip").first.hover(); x.page.wait_for_timeout(700)
    fa, fb = a.js(FLIP), b.js(FLIP)
    R.check("[발표의 길 2] lays out 카드에 마우스를 올리면 뒤집히고 뒷면의 글이 같다", fa, fb)
    R.ok("[발표의 길 2] 첫 카드만 뒤집혀 있다", [x[0] for x in fa] == ["true", "false", "false", "false"], [x[0] for x in fa])
    R.ok("[발표의 길 1~3] 첫 화면에서는 API를 부르지 않는다", not a.reqs and not b.reqs, [len(a.reqs), len(b.reqs)])
    a.shot("path-1-home")
    for x in (a, b): x.page.locator('main.home a.btn[href="#/read"]').first.click(); x.ready()
    R.check("[발표의 길 4] 그날의 경기 읽기: 부르는 주소와 횟수", sorted(a.reqs), sorted(b.reqs))
    ea, eb = a.ex(), b.ex()
    R.check("[발표의 길 4] 경기 머리와 점수판", ea["head"], eb["head"])
    R.check("[발표의 길 4] 전 타석의 문장, 표현의 자리와 열쇠와 표시", [h["pas"] for h in ea["halves"]], [h["pas"] for h in eb["halves"]])
    R.check("[발표의 길 4] 탭의 이름과 차례, 고른 탭, 탭 오른쪽의 작은 진도", [a.js(TABS_N), a.js(MINI)], [b.js(TABS_N), b.js(MINI)])
    for x in (a, b): x.page.locator('[data-jump="3B"]').first.click(); x.page.wait_for_timeout(1300)
    ya, yb = a.js("Math.round(document.querySelector('#h-3B').getBoundingClientRect().top)"), b.js("Math.round(document.querySelector('#h-3B').getBoundingClientRect().top)")
    R.ok("[발표의 길 5] 점수판에서 TB의 3회 칸을 누르면 3회말로 내려간다 (두 묶음에서 같은 자리)", abs(ya - yb) <= 1 and 0 <= ya < 200, [ya, yb])
    for i, (name, sel, hk) in enumerate(TARGETS):
        for x in (a, b): x.click(sel, 1.9)
        sa, ca = a.js(SPOT), a.card()
        R.check(f"[발표의 길 {(5, 7, 8)[i]}] {name}: 밑줄과 뜻풀이 줄, 카드의 내용과 차례, 작은 진도", [sa, ca, a.js(MINI), a.head()], [b.js(SPOT), b.card(), b.js(MINI), b.head()])
        R.ok(f"[발표의 길 {(5, 7, 8)[i]}] {name}: 그 말에 밑줄이 그어지고 뜻풀이 줄이 나오고 카드가 열린다", bool(sa["word"]) and " sel" in sa["word"][2] and bool(sa["gls"]) and ca["idle"] is False, [sa["word"][1] if sa["word"] else None, len(sa["gls"] or ""), a.js(MINI)])
        if i == 0:
            a.shot("path-5-lays-out")
            for x in (a, b): x.click('#card [data-chip="en:dive|V"]', 1.6)
            R.check("[발표의 길 6] 카드에서 dives를 누르면 그 말의 카드로 넘어간다", a.card(), b.card())
            R.ok("[발표의 길 6] 넘어간 카드가 dive의 카드다", a.card()["idle"] is False and "dive" in json.dumps(a.card(), ensure_ascii=False), "")
    for x in (a, b): x.click('[data-done="9B"]', 1.2)
    ea, eb = a.ex(), b.ex()
    R.check("[발표의 길 9] 이 회 다 읽었어요: 9회말의 표시와 회 끝", [[h["pas"], h["hend"]] for h in ea["halves"] if h["key"] == "9B"], [[h["pas"], h["hend"]] for h in eb["halves"] if h["key"] == "9B"])
    R.check("[발표의 길 9] 점수판의 그 칸과 경기 머리", ea["head"], eb["head"])
    R.check("[발표의 길] 끝난 뒤의 공부 기록 (두 묶음 모두 pbw3)", store(a, "pbw3"), store(b, "pbw3"))
    R.check("[발표의 길] 그동안 부른 주소와 횟수", sorted(a.reqs), sorted(b.reqs))
    a.shot("path-9-done"); a.close(); b.close()

def preview(R):
    """묶은 결과(저장소 밖의 폴더에 묶어 vite preview로 연 것, 4173번)를 예전 화면과 견준다"""
    env = R.env; base = env.PREVIEW
    h = R.side(base, "묶은 화면(첫 화면)", block=True); time.sleep(1.5)
    fonts = h.js("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/\"/g, '') + ' ' + f.weight).filter((v, i, a) => a.indexOf(v) === i).sort()")
    R.ok("묶은 첫 화면: 글꼴 넷이 올라오고 그림 열한 장이 다 보인다", len(fonts) >= 4 and h.js("[...document.images].every(i => i.complete && i.naturalWidth > 0) && document.images.length") == 8 + 3, [fonts, h.js("document.images.length")])
    lst = h.js("[...document.querySelectorAll('.check li')].map(li => [li.querySelector('strong').textContent, li.querySelector('b').textContent])")
    line = "옮기는 중인 화면은 하나씩 옮겨 채웁니다." in h.js("document.querySelector('main').textContent")
    R.ok("묶은 첫 화면: 점검표가 옮긴 화면을 옮김으로 적고, 그 아래 한 줄은 남은 화면이 있을 때만 보인다", len(lst) == 6 and [x[0] for x in lst if x[1] != "옮김"] == [name for name, rid in TODO] and line == bool(TODO), [lst, line])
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
    n.shot("preview-quiz")
    R.ok("묶은 화면: 맞대결을 열기 전에는 맞대결 자료를 읽지 않는다", not n.rels, n.rels)
    n.page.click('#tabs .tab[href="#/rel"]'); o.page.click('#tabs [data-tab="rel"]'); n.page.wait_for_selector("#ego", timeout=WAIT); o.page.wait_for_selector("#ego", timeout=WAIT); n.page.wait_for_timeout(900)
    R.ok("묶은 화면: 맞대결을 열 때 따로 묶인 자료를 한 번 읽는다", len(n.rels) == 1 and "/assets/relations-" in n.rels[0], [u.split("/")[-1] for u in n.rels])
    R.check("묶은 화면: 맞대결의 선수 고르기, 가운데 선수, 양쪽의 줄", n.js(REL), o.js(REL))
    w = n.js(WIRES); R.ok("묶은 화면: 맞대결의 선이 줄마다 그어진다", w and not w["narrow"] and w["paths"] == w["rows"] > 0, w)
    src = json.loads((ROOT / "web" / "relations.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";")); got = json.loads(n.js("JSON.stringify(window.RELATIONS)"))
    R.ok("묶은 화면: 따로 묶인 맞대결 자료의 내용이 web/relations.js와 같다", got == src, f"선수 {len(got['p'])}명, 이름 {len(got['names'])}개, 동사 {len(got['verbs'])}개")
    n.shot("preview-rel"); n.close(); o.close()

SECTIONS = {"en": en, "es": es, "both": both, "fail": fail, "narrow": narrow, "mid": mid, "keys": keys, "motion": motion, "beats": beats, "pick": pick, "recap": recap, "prep": prep, "quiz": quiz, "rel": rel, "preview": preview, "path": path}

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

class Env: pass

def main():
    ap = argparse.ArgumentParser(description="예전 화면(web/)과 새 화면(app/)을 같은 경기로 견준다. MLB Stats API를 부른다.")
    ap.add_argument("sections", nargs="*", help="돌릴 것. 비우면 preview와 path를 뺀 전부")
    ap.add_argument("--new", default="http://localhost:5173/", help="새 화면의 주소 (npm run dev)")
    ap.add_argument("--preview", default="http://localhost:4173/", help="묶은 화면의 주소 (npm run preview)")
    ap.add_argument("--shots", help="화면 그림을 남길 폴더. 저장소 밖이어야 한다")
    ap.add_argument("--cache", help="받은 응답을 두고 다시 쓸 폴더. 저장소 밖이어야 한다")
    ap.add_argument("--live", help="path에서 쓴다. 지금 올라가 있는 묶음(app/dist)을 연 주소")
    ap.add_argument("--rel-real", action="store_true", help="rel에서 처음 두 장면(두 경기, 주소 열 개)을 실제 API로 받는다. 사용자가 시켰을 때만 준다")
    a = ap.parse_args()
    names = a.sections or [k for k in SECTIONS if k not in ("preview", "path")]
    bad = [n for n in names if n not in SECTIONS]
    if bad: sys.exit(f"모르는 이름: {bad}. 고를 수 있는 것: {list(SECTIONS)}")
    env = Env()
    env.NEW, env.PREVIEW, env.OUT, env.cache, env.real, env.rel_real, env.LIVE = a.new, a.preview, None, {}, [], a.rel_real, a.live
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

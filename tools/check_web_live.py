#!/usr/bin/env python3
"""페이지(web/)를 실제 MLB Stats API 에 붙여 한 바퀴 돌려 본다.

web/ 을 임시 포트의 정적 서버로 띄우고, 설치된 Chrome 을 Playwright 로 열어 화면마다 있어야 할 것이 있는지 센다.
브라우저를 새로 받지 않는다 (channel="chrome"). Chrome 이 없으면 건너뛰고 그렇게 알린다.
화면 하나를 볼 때마다 새 브라우저 컨텍스트를 열어서 저장된 공부 기록(localStorage)이 섞이지 않는다.

보는 것 (기본 날짜는 2026-10-28, 월드시리즈 5차전)
  읽기(영어)      반 이닝(.half), 타석(.pa), 점수판의 칸(#ghead .line a)의 수가 API 가 준 것과 같다
  읽기(스페인어)  문장을 받지 못한 타석(.pa .empty)이 없다
  표현 누르기     .half .u 하나를 누르면 그 문장 바로 아래의 .gls 안에 .ge 가 생기고 #card h2 가 채워진다
  문제(영어)      .q 가 8개 이상이고 .pool 이 하나 이상 있다
  기사(영어)      .recap p.sent 가 5개 이상이다
  맞대결(영어)    #ego .me 가 뜨고, .side li .u 하나를 누르면 #relsent .rrow 가 생긴다
  모든 화면       console error 와 page error 가 없다
그리고 정규시즌 하루와 연장전이 있었던 경기 하나를 읽기 화면만 같은 방식으로 본다.
덧붙여 스페인어 읽기 화면에서 바꿔 쓸 말(alt)이 있는 표현을 눌러, 카드의 "말의 자리"에 세로축이 그려지고
기록 문장 빈도가 적히는지 본다 (사전의 스페인어 칸 fo, alt 가 화면에 닿는지).

    uv run --group web python tools/check_web_live.py
    uv run --group web python tools/check_web_live.py --json data/tables/lex/web_live.json --shots /tmp/pbw --show

기대하는 수는 페이지가 받은 feed/live 응답을 가로채서 센다. 그래서 API 를 따로 부르지 않는다.
실패해도 화면을 고치지 않는다. 무엇이 어떻게 실패했는지만 적는다. 실패한 점검이 있으면 종료 코드 1,
Chrome 이나 Playwright 가 없어 건너뛰면 0 이다.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import sys
import threading
import time
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
WAIT = 45_000  # 화면이 뜨기를 기다리는 한도 (밀리초). 경기 하나에 API 를 네 번 부른다


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):  # 요청마다 한 줄씩 찍지 않는다
        pass


def serve(directory: Path):
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


class Screen:
    """화면 하나. 새 컨텍스트로 열고, 오류와 feed/live 응답을 모아 둔다."""

    shots: Path | None = None  # 화면을 그림으로 남길 폴더 (--shots)

    def shot(self, name: str) -> None:
        if Screen.shots:
            Screen.shots.mkdir(parents=True, exist_ok=True)
            self.page.screenshot(path=str(Screen.shots / (name.replace(" ", "_").replace(":", "") + ".png")))

    def __init__(self, browser, base: str, query: str, pause: float):
        self.ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        self.page = self.ctx.new_page()
        self.errors: list[str] = []
        self.feeds: dict[int, dict] = {}
        self.page.on("console", lambda m: self.errors.append("console: " + m.text[:300]) if m.type == "error" else None)
        self.page.on("pageerror", lambda e: self.errors.append("pageerror: " + str(e)[:300]))
        self.page.on("response", self._on_response)
        self.url = f"{base}/index.html?{query}"
        time.sleep(pause)  # 화면을 잇달아 열 때 API 를 몰아서 부르지 않게
        self.page.goto(self.url, wait_until="domcontentloaded")

    def _on_response(self, r):
        if "/feed/live" in r.url and r.ok:
            try:
                self.feeds[int(r.url.split("/game/")[1].split("/")[0])] = r.json()
            except Exception:  # 응답을 못 읽어도 점검은 이어 간다 (기대하는 수만 비게 된다)
                pass

    def count(self, sel: str) -> int:
        return self.page.locator(sel).count()

    def wait(self, sel: str, timeout: int = WAIT) -> bool:
        try:
            self.page.wait_for_selector(sel, timeout=timeout, state="attached")
            return True
        except Exception:
            return False

    def shown_pk(self) -> int | None:
        v = self.page.locator('.game[aria-pressed="true"]').first.get_attribute("data-pk") if self.count('.game[aria-pressed="true"]') else None
        return int(v) if v else None

    def expected(self, pk: int | None) -> dict:
        """페이지가 받은 feed/live 에서 센 타석과 반 이닝의 수. 페이지처럼 기록 문장이 있는 타석만 센다."""
        feed = self.feeds.get(pk or -1)
        if not feed:
            return {}
        plays = [p for p in feed["liveData"]["plays"]["allPlays"] if (p.get("result") or {}).get("description")]
        return {"pa": len(plays), "halves": len({(p["about"]["inning"], p["about"]["isTopInning"]) for p in plays})}

    def close(self):
        self.ctx.close()


def check_read(browser, base, date, lang, pk, pause, want=None, want_axis=False):
    """읽기 화면. pk 를 주면 그 경기를 눌러서 연다 (주지 않으면 페이지가 고른 그날의 첫 경기)."""
    out = []
    s = Screen(browser, base, f"lang={lang}&tab=read&date={date}", pause)
    try:
        ok = s.wait(".half")
        if ok and pk and s.shown_pk() != pk:
            if not s.count(f'.game[data-pk="{pk}"]'):
                return [(f"{date} {lang} 읽기", False, f"경기 {pk} 가 그날의 목록에 없다")], s.errors
            s.page.click(f'.game[data-pk="{pk}"]')
            ok = s.wait("#tabs [data-tab=read]")
            if ok:
                s.page.click("#tabs [data-tab=read]")  # 경기를 바꾸면 예습으로 돌아가므로 읽기를 다시 고른다
                try:
                    s.page.wait_for_function("pk => document.querySelector('.game[aria-pressed=\"true\"]')?.dataset.pk === String(pk) && document.querySelectorAll('.half').length > 0",
                                             arg=pk, timeout=WAIT)
                except Exception:
                    ok = False
        name = f"{date}{' 경기 ' + str(pk) if pk else ''} {lang} 읽기"
        if not ok:
            return [(name, False, "읽기 화면(.half)이 뜨지 않았다. " + (s.page.locator("#msg").inner_text()[:200] if s.count("#msg") else ""))], s.errors
        shown = s.shown_pk()
        exp = s.expected(shown)
        halves, pa, cells, empty = s.count(".half"), s.count(".pa"), s.count("#ghead .line a"), s.count(".pa .empty")
        note = f"경기 {shown}: 반 이닝 {halves}, 타석 {pa}, 점수판 칸 {cells}, 빈 문장 {empty} (API: 반 이닝 {exp.get('halves')}, 타석 {exp.get('pa')})"
        if lang == "en":
            good = bool(exp) and halves == exp["halves"] and pa == exp["pa"] and cells == halves
            if want:  # 지시서가 적어 둔 수와도 맞는가
                good = good and halves == want["halves"] and pa == want["pa"] and cells == want["halves"]
                note += f" (기대: 반 이닝 {want['halves']}, 타석 {want['pa']})"
            out.append((name + ": 반 이닝과 타석의 수", good, note))
        else:
            out.append((name + ": 전 타석에 문장이 있다", bool(exp) and empty == 0 and pa == exp["pa"], note))
        # 표현 하나를 누른다
        if s.count(".half .u"):
            u = s.page.locator(".half .u").first
            key = u.evaluate("el => el.closest('[data-s]').dataset.s")
            word = u.inner_text()
            u.click()
            got_ge = s.wait(f'.gls[data-g="{key}"] .ge', 5000)
            below = s.page.evaluate("key => { const p = document.querySelector(`[data-s=\"${key}\"]`); return !!p && p.nextElementSibling?.dataset.g === key; }", key)
            title = s.page.locator("#card h2").inner_text() if s.count("#card h2") else ""
            out.append((name + ": 표현을 누르면 뜻풀이 줄과 카드", bool(got_ge and below and title.strip()),
                        f"누른 말 {word!r}, 문장 바로 아래 .gls 의 .ge {'있음' if got_ge and below else '없음'}, 카드 제목 {title!r}"))
        else:
            out.append((name + ": 표현을 누르면 뜻풀이 줄과 카드", False, ".half .u 가 하나도 없다"))
        s.shot(name)
        if lang == "es" and want_axis:
            # 바꿔 쓸 말이 있는 표현을 골라 누른다: 카드의 세로축과 기록 문장 빈도
            idx = s.page.evaluate("""() => [...document.querySelectorAll('.half .u')].findIndex(n => {
                const [l, ...k] = n.dataset.id.split(':'), u = window.LEXICON[l] && window.LEXICON[l].units[k.join(':')];
                return u && u.alt && u.alt.length >= 2 && u.fo > 0; })""")
            if idx < 0:
                out.append((name + ": 카드의 세로축(바꿔 쓸 말)", False, "바꿔 쓸 말과 기록 문장 빈도가 있는 표현이 이 경기의 읽기 화면에 없다"))
            else:
                u = s.page.locator(".half .u").nth(idx)
                word = u.inner_text()
                u.click()
                s.wait("#card .cross", 5000)
                up = s.count("#card .cross:not(.flat) .up .chip") + s.count("#card .cross:not(.flat) .dn .chip")
                freq = s.page.locator("#card .freq").inner_text() if s.count("#card .freq") else ""
                group = s.page.locator("#card .tagline").inner_text().replace("\n", " ") if s.count("#card .tagline") else ""
                out.append((name + ": 카드의 세로축(바꿔 쓸 말)", up >= 1 and "기록 문장에" in freq,
                            f"누른 말 {word!r}, 세로축의 말 {up}개, 빈도 줄 {freq!r}, 꼬리표 {group!r}"))
                s.shot(name + " 카드")
        return out, s.errors
    finally:
        s.close()


def check_quiz(browser, base, date, pause):
    s = Screen(browser, base, f"lang=en&tab=quiz&date={date}", pause)
    try:
        ok = s.wait(".q")
        q, pool = s.count(".q"), s.count(".pool")
        s.shot(f"{date} en 문제")
        return [(f"{date} en 문제", ok and q >= 8 and pool >= 1, f".q {q}개, .pool {pool}개")], s.errors
    finally:
        s.close()


def check_recap(browser, base, date, pause):
    s = Screen(browser, base, f"lang=en&tab=recap&date={date}", pause)
    try:
        ok = s.wait(".recap p.sent")
        n = s.count(".recap p.sent")
        s.shot(f"{date} en 기사")
        return [(f"{date} en 기사", ok and n >= 5, f".recap p.sent {n}개")], s.errors
    finally:
        s.close()


def check_rel(browser, base, date, player, pause):
    s = Screen(browser, base, f"lang=en&tab=rel&player={player}&date={date}", pause)
    try:
        ok = s.wait("#ego .me")
        me = s.page.locator("#ego .me").inner_text().replace("\n", " ") if ok else ""
        out = [(f"{date} en 맞대결(선수 {player})", ok, f"#ego .me: {me[:60]!r}")]
        if ok and s.count(".side li .u"):
            s.page.locator(".side li .u").first.click()
            got = s.wait("#relsent .rrow")
            n = s.count("#relsent .rrow")
            err = s.page.locator("#relsent .err").inner_text()[:200] if s.count("#relsent .err") else ""
            s.shot(f"{date} en 맞대결")
            out.append((f"{date} en 맞대결: 동사를 누르면 그 타석의 문장", got and n >= 1, f"#relsent .rrow {n}개 {err}"))
        elif ok:
            out.append((f"{date} en 맞대결: 동사를 누르면 그 타석의 문장", False, ".side li .u 가 하나도 없다"))
        return out, s.errors
    finally:
        s.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="web/ 을 실제 MLB Stats API 에 붙여 점검한다")
    ap.add_argument("--date", default="2026-10-28", help="전 화면을 볼 날짜 (기본: 2026년 월드시리즈 5차전)")
    ap.add_argument("--expect-halves", type=int, default=None, help="그 경기의 반 이닝 수 (기본 날짜에서는 18)")
    ap.add_argument("--expect-pa", type=int, default=None, help="그 경기의 타석 수 (기본 날짜에서는 70)")
    ap.add_argument("--player", default="660271", help="맞대결 화면을 열 선수 번호")
    ap.add_argument("--season-date", default="2026-09-17", help="읽기 화면만 볼 정규시즌 하루")
    ap.add_argument("--extra-game", default="2026-09-16:823655", help="읽기 화면만 볼 연장전 경기 (날짜:gamePk)")
    ap.add_argument("--pause", type=float, default=1.5, help="화면과 화면 사이에 쉬는 초")
    ap.add_argument("--show", action="store_true", help="브라우저 창을 띄워서 돈다")
    ap.add_argument("--json", default=None, help="결과를 이 파일에도 쓴다")
    ap.add_argument("--shots", default=None, help="화면을 그림으로 남길 폴더")
    a = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("건너뜀: playwright 가 없다. uv sync --group web 으로 깐다")
        return 0
    want = None
    if a.date == "2026-10-28" or a.expect_halves or a.expect_pa:
        want = {"halves": a.expect_halves or 18, "pa": a.expect_pa or 70}
    Screen.shots = Path(a.shots) if a.shots else None
    httpd, base = serve(WEB)
    results, errors = [], {}
    t0 = time.time()
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome", headless=not a.show)
        except Exception as exc:
            print(f"건너뜀: 설치된 Chrome 을 열지 못했다 ({str(exc).splitlines()[0][:200]})")
            httpd.shutdown()
            return 0
        version = browser.version
        ex_date, ex_pk = a.extra_game.split(":")
        plan = [
            ("읽기 en", lambda: check_read(browser, base, a.date, "en", None, a.pause, want)),
            ("읽기 es", lambda: check_read(browser, base, a.date, "es", None, a.pause, want_axis=True)),
            ("문제", lambda: check_quiz(browser, base, a.date, a.pause)),
            ("기사", lambda: check_recap(browser, base, a.date, a.pause)),
            ("맞대결", lambda: check_rel(browser, base, a.date, a.player, a.pause)),
            ("정규시즌 en", lambda: check_read(browser, base, a.season_date, "en", None, a.pause)),
            ("정규시즌 es", lambda: check_read(browser, base, a.season_date, "es", None, a.pause)),
            ("연장전 en", lambda: check_read(browser, base, ex_date, "en", int(ex_pk), a.pause)),
            ("연장전 es", lambda: check_read(browser, base, ex_date, "es", int(ex_pk), a.pause)),
        ]
        for label, run in plan:
            try:
                rows, errs = run()
            except Exception as exc:  # 점검 하나가 죽어도 나머지는 본다
                rows, errs = [(label, False, f"점검이 중간에 멈췄다: {type(exc).__name__}: {str(exc).splitlines()[0][:200]}")], []
            results += rows
            errors[label] = errs
        browser.close()
    httpd.shutdown()
    n_err = sum(len(v) for v in errors.values())
    results.append(("모든 화면: console error 와 page error 가 없다", n_err == 0, f"오류 {n_err}건" + "".join(f"\n      [{k}] {e}" for k, v in errors.items() for e in v[:5])))
    failed = [r for r in results if not r[1]]
    print(f"Chrome {version}, {base}, {time.time() - t0:.0f}초")
    for name, ok, note in results:
        print(f"  {'통과' if ok else '실패'}  {name}\n        {note}")
    print(f"점검 {len(results)}개 가운데 통과 {len(results) - len(failed)}, 실패 {len(failed)}")
    if a.json:
        Path(a.json).write_text(json.dumps({"chrome": version, "date": a.date, "results": [{"name": n, "ok": ok, "note": note} for n, ok, note in results],
                                            "errors": errors}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

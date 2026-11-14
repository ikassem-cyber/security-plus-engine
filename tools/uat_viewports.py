"""Automated UAT-style browser checks (B-18): page render at laptop and mobile width, plus a persistence round trip.

    .venv-web/bin/python tools/uat_viewports.py --out <scratch dir>            # both checks
    .venv-web/bin/python tools/uat_viewports.py --out <scratch dir> --only viewports|persistence

Automated checks only. They are NOT human acceptance and say nothing about learning or exam readiness.

Safety:
  * every app server is started through tools/run_web.sh (binds 127.0.0.1) with a fresh SPE_DATA_DIR created under
    --out; the script refuses to run if that directory resolves inside the repository (so data/user/ is never used);
  * data/user/ contents are never read; only its file digests are compared before and after (as tools/run_e2e.sh does);
  * screenshots and the JSON result go to --out (keep it outside the repository); nothing is written to the repo;
  * each server is stopped (process group SIGTERM, then SIGKILL) before the script exits.

Per page and viewport it records: horizontal page overflow (document scrollWidth > viewport width), elements whose
right edge passes the viewport without a clipping/scrolling ancestor, Streamlit exceptions and error alerts, browser
console/page errors, failed requests, whether the page heading is visible and the amount of visible main text.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WEB_APP = REPO / "src" / "security_plus_engine" / "web_app.py"
LIB_DIR = Path.home() / ".cache" / "spe-browser-libs" / "root" / "usr" / "lib" / "x86_64-linux-gnu"
VIEWPORTS = {"laptop": (1366, 768), "mobile": (390, 844)}
# Pages whose st.header differs from the sidebar label (web_app.py: page_today, page_objective_mastery).
HEADERS = {"Today": "Today's study plan", "Objective Mastery": "Objective mastery"}
TIMEOUT_MS = 60_000

OVERFLOW_JS = """() => {
  const vw = window.innerWidth;
  const doc = document.documentElement;
  const main = document.querySelector('[data-testid="stMain"]');
  const clipped = (el) => {
    for (let p = el.parentElement; p && p !== document.body && p !== doc; p = p.parentElement) {
      const ox = getComputedStyle(p).overflowX;
      if (ox === 'auto' || ox === 'scroll' || ox === 'hidden' || ox === 'clip') {
        const r = p.getBoundingClientRect();
        if (r.right <= vw + 1) return true;
      }
    }
    return false;
  };
  const offenders = [];
  if (main) {
    for (const el of main.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) continue;
      if (r.right > vw + 1 && !clipped(el)) {
        const tid = el.closest('[data-testid]');
        offenders.push({tag: el.tagName.toLowerCase(), testid: tid ? tid.getAttribute('data-testid') : null,
                        right: Math.round(r.right), text: (el.innerText || '').trim().slice(0, 80)});
      }
    }
  }
  // boxes that scroll sideways inside themselves (e.g. wide tables): not page overflow, but reported
  const inner = [];
  if (main) {
    for (const el of main.querySelectorAll('*')) {
      const ox = getComputedStyle(el).overflowX;
      if ((ox === 'auto' || ox === 'scroll') && el.scrollWidth > el.clientWidth + 1) {
        const tid = el.closest('[data-testid]');
        inner.push({testid: tid ? tid.getAttribute('data-testid') : el.tagName.toLowerCase(),
                    scroll_width: el.scrollWidth, client_width: el.clientWidth});
      }
    }
  }
  return {inner_scroll_boxes: inner.slice(0, 15), inner_scroll_count: inner.length,vw: vw, doc_scroll_width: doc.scrollWidth, body_scroll_width: document.body.scrollWidth,
          main_scroll_width: main ? main.scrollWidth : null, main_client_width: main ? main.clientWidth : null,
          offenders: offenders.slice(0, 15), offender_count: offenders.length,
          main_text_chars: main ? main.innerText.trim().length : 0};
}"""


def page_names():
    """PAGES read from web_app.py by parsing (importing it would run the Streamlit app)."""
    tree = ast.parse(WEB_APP.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "PAGES" for t in node.targets):
            return list(ast.literal_eval(node.value))
    raise SystemExit("PAGES not found in web_app.py")


def user_digests():
    """sha256 of every file under data/user (names and digests only; contents are never printed or parsed)."""
    root = REPO / "data" / "user"
    if not root.is_dir():
        return {}
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    def __init__(self, data_dir, log_path):
        self.data_dir, self.log_path, self.port, self.proc = Path(data_dir), Path(log_path), free_port(), None

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}/"

    def start(self, timeout=120):
        env = {**os.environ, "SPE_DATA_DIR": str(self.data_dir)}
        with open(self.log_path, "ab") as log:
            self.proc = subprocess.Popen([str(REPO / "tools" / "run_web.sh"), "--server.port", str(self.port),
                                          "--server.fileWatcherType", "none"], cwd=REPO, env=env, stdout=log,
                                         stderr=subprocess.STDOUT, start_new_session=True)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"server exited early; see {self.log_path}")
            try:
                with urllib.request.urlopen(self.url + "_stcore/health", timeout=2) as r:
                    if r.status == 200:
                        return self
            except OSError:
                pass
            time.sleep(0.25)  # bounded health polling during start-up
        raise RuntimeError(f"server not healthy in {timeout}s; see {self.log_path}")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            os.killpg(self.proc.pid, signal.SIGTERM)
            try:
                self.proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, signal.SIGKILL)
                self.proc.wait()
        self.proc = None


class Browser:
    def __init__(self, pw, browser, width, height):
        self.context = browser.new_context(viewport={"width": width, "height": height})
        self.context.set_default_timeout(TIMEOUT_MS)
        self.page = self.context.new_page()
        self.events = []
        p = self.page
        p.on("console", lambda m: self.events.append(f"console {m.type}: {m.text}") if m.type == "error" else None)
        p.on("pageerror", lambda e: self.events.append(f"pageerror: {e}"))
        p.on("requestfailed", lambda r: self.events.append(f"requestfailed {r.method} {r.url} {r.failure}"))
        p.on("response", lambda r: self.events.append(f"HTTP {r.status} {r.url}") if r.status >= 400 else None)

    @property
    def main(self):
        return self.page.locator('[data-testid="stMain"]')

    @property
    def sidebar(self):
        return self.page.locator('[data-testid="stSidebar"]')

    def idle(self):
        from playwright.sync_api import expect
        expect(self.page.locator('[data-testid="stApp"]')).to_be_visible()
        expect(self.page.locator('[data-testid="stApp"][data-test-script-state="running"]')).to_have_count(0)

    def open(self, url):
        self.page.goto(url)
        self.idle()
        self.main.get_by_role("heading").first.wait_for()

    SIDEBAR_OPEN_JS = ("() => { const s = document.querySelector('[data-testid=stSidebar]'); if (!s) return false; "
                       "const r = s.getBoundingClientRect(); return r.right > 0 && r.width > 0; }")

    def sidebar_open(self):
        # A collapsed Streamlit sidebar is translated off-screen (still 'visible' to Playwright), so use its geometry.
        return bool(self.page.evaluate(self.SIDEBAR_OPEN_JS))

    def _click_first(self, selectors):
        for sel in selectors:
            loc = self.page.locator(sel)
            if loc.count() and loc.first.is_visible():
                loc.first.click()
                return sel
        return None

    def ensure_sidebar(self, want_open):
        if self.sidebar_open() == want_open:
            return "unchanged"
        if want_open:
            used = self._click_first(['[data-testid="stExpandSidebarButton"]',
                                      '[data-testid="stSidebarCollapsedControl"] button'])
        else:
            self.sidebar.hover()
            used = self._click_first(['[data-testid="stSidebarCollapseButton"] button',
                                      '[data-testid="stSidebarCollapseButton"]'])
        self.page.wait_for_function(f"(w) => ({self.SIDEBAR_OPEN_JS})() === w", arg=want_open, timeout=10_000)
        self.page.wait_for_timeout(400)  # let the slide-in/out transition finish before clicking or measuring
        return used

    def go(self, name, narrow):
        from playwright.sync_api import expect
        self.ensure_sidebar(True)
        self.sidebar.get_by_text(name, exact=True).click()
        self.idle()
        if narrow:  # on a phone the open sidebar covers the page; close it before measuring, as a user would
            self.ensure_sidebar(False)
        expect(self.main.get_by_role("heading", name=HEADERS.get(name, name), exact=True)).to_be_visible()
        self.idle()

    def full_screenshot(self, path, w, h):
        """Streamlit scrolls inside stMain, so full_page=True captures only one screen. Grow the viewport to the
        content height for the screenshot, then restore it (measurements are taken before this)."""
        tall = self.page.evaluate("() => { const m = document.querySelector('[data-testid=stMain]');"
                                  " return m ? m.scrollHeight : document.documentElement.scrollHeight; }")
        self.page.set_viewport_size({"width": w, "height": max(h, min(int(tall), 12000))})
        self.idle()
        self.page.screenshot(path=str(path))
        self.page.set_viewport_size({"width": w, "height": h})
        self.idle()

    def close(self):
        self.context.close()


def check_viewports(pw, browser, out, pages):
    data = Path(tempfile.mkdtemp(prefix="data-viewports-", dir=out))
    server = Server(data, out / "server-viewports.log").start()
    results = []
    try:
        for vp_name, (w, h) in VIEWPORTS.items():
            b = Browser(pw, browser, w, h)
            try:
                b.open(server.url)
                for n, name in enumerate(pages, 1):
                    mark = len(b.events)
                    row = {"viewport": vp_name, "size": f"{w}x{h}", "page": name}
                    try:
                        b.go(name, narrow=w < 600)
                        m = b.page.evaluate(OVERFLOW_JS)
                        row.update(m)
                        row["heading_visible"] = True
                        row["exceptions"] = b.page.locator('[data-testid="stException"]').count()
                        row["error_alerts"] = b.page.locator('[data-testid="stAlertContentError"]').count()
                        row["page_horizontal_overflow"] = m["doc_scroll_width"] > w + 1
                        shot = out / "screenshots" / f"{vp_name}-{n:02d}-{re.sub(r'[^a-z0-9]+', '-', name.lower())}.png"
                        shot.parent.mkdir(parents=True, exist_ok=True)
                        b.full_screenshot(shot, w, h)
                        row["screenshot"] = str(shot)
                    except Exception as exc:  # recorded as a check failure, the run continues
                        row["error"] = f"{type(exc).__name__}: {str(exc).splitlines()[0] if str(exc) else ''}"
                        row["heading_visible"] = False
                    row["browser_events"] = b.events[mark:]
                    results.append(row)
            finally:
                b.close()
    finally:
        server.stop()
    return {"data_dir": str(data), "server_log": str(out / "server-viewports.log"), "pages": results}


def check_persistence(pw, browser, out):
    """Answer one Adaptive Session question, restart the server on the same data dir, check the answer is still there."""
    from playwright.sync_api import expect
    data = Path(tempfile.mkdtemp(prefix="data-persist-", dir=out))
    hist = data / "study_history.json"
    steps, ok = [], True
    server = Server(data, out / "server-persist-1.log").start()
    try:
        b = Browser(pw, browser, 1366, 768)
        b.open(server.url)
        b.go("Adaptive Session", narrow=False)
        box = b.main.get_by_role("combobox", name="Objective")
        box.scroll_into_view_if_needed()
        b.idle()
        box.click()
        b.page.get_by_role("option", name="1.1", exact=True).click()
        b.idle()
        b.main.get_by_role("button", name="Start adaptive session", exact=True).click()
        expect(b.main.get_by_role("button", name="Submit answer")).to_be_visible()
        b.idle()
        qid = b.main.get_by_text(re.compile(r"^Q\d{4} · Objective")).first.inner_text().split(" ")[0]
        b.main.get_by_role("radiogroup", name="Your answer").locator('[data-testid="stRadioOption"]').nth(0).click()
        b.main.get_by_role("radiogroup", name=re.compile(r"^How confident are you\?")) \
            .locator('[data-testid="stRadioOption"]').nth(0).click()
        b.main.get_by_role("button", name="Submit answer", exact=True).click()
        expect(b.main.locator('[data-testid="stAlert"]').filter(has_text="Next step:")).to_be_visible()
        b.idle()
        rows = json.loads(hist.read_text(encoding="utf-8")) if hist.exists() else []
        steps.append({"step": "answered one question before restart", "question_id": qid, "rows_saved": len(rows),
                      "saved_question_ids": [r.get("question_id") for r in rows]})
        ok &= len(rows) == 1 and rows[0].get("question_id") == qid
        before = hashlib.sha256(hist.read_bytes()).hexdigest() if hist.exists() else None
        b.go("Dashboard", narrow=False)
        steps.append({"step": "dashboard before restart", "answers_saved_metric": _metric(b, "Answers saved")})
        b.close()
    finally:
        server.stop()
    steps.append({"step": "server stopped", "history_sha256": before})
    server = Server(data, out / "server-persist-2.log").start()
    try:
        b = Browser(pw, browser, 1366, 768)
        b.open(server.url)
        b.go("Dashboard", narrow=False)
        metric = _metric(b, "Answers saved")
        after = hashlib.sha256(hist.read_bytes()).hexdigest() if hist.exists() else None
        steps.append({"step": "after restart (new server process, new browser context)", "answers_saved_metric": metric,
                      "history_sha256": after, "sidebar_history_path_shown":
                      b.sidebar.get_by_text(str(hist.resolve())).count() > 0})
        ok &= metric == "1" and after == before
        b.go("Progress Analytics", narrow=False)
        b.page.screenshot(path=str(out / "screenshots" / "persistence-after-restart-progress.png"), full_page=True)
        b.go("Dashboard", narrow=False)
        b.page.screenshot(path=str(out / "screenshots" / "persistence-after-restart-dashboard.png"), full_page=True)
        steps.append({"step": "browser events after restart", "events": b.events})
        b.close()
    finally:
        server.stop()
    return {"data_dir": str(data), "passed": bool(ok), "steps": steps}


def _metric(b, label):
    box = b.main.locator('[data-testid="stMetric"]').filter(has_text=label)
    return box.locator('[data-testid="stMetricValue"]').inner_text().strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, help="output directory for screenshots, logs, data dirs (outside the repo)")
    ap.add_argument("--only", choices=("viewports", "persistence"))
    args = ap.parse_args()
    out = Path(args.out).resolve()
    if out == REPO or REPO in out.parents:
        raise SystemExit("--out must be outside the repository (temporary data dirs and screenshots go there)")
    out.mkdir(parents=True, exist_ok=True)
    (out / "screenshots").mkdir(exist_ok=True)
    if LIB_DIR.is_dir():
        os.environ["LD_LIBRARY_PATH"] = f"{LIB_DIR}:{os.environ.get('LD_LIBRARY_PATH', '')}".rstrip(":")
    from playwright.sync_api import sync_playwright, expect
    expect.set_options(timeout=TIMEOUT_MS)
    before = user_digests()
    result = {"note": "Automated UAT-style checks; not human acceptance.", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        result["chromium"] = browser.version
        try:
            if args.only in (None, "viewports"):
                result["viewports"] = check_viewports(pw, browser, out, page_names())
            if args.only in (None, "persistence"):
                result["persistence"] = check_persistence(pw, browser, out)
        finally:
            browser.close()
    after = user_digests()
    result["data_user_unchanged"] = before == after
    result["data_user_files"] = len(before)
    (out / "uat-result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    for row in result.get("viewports", {}).get("pages", []):
        flags = []
        if row.get("error"):
            flags.append("ERROR " + row["error"])
        if row.get("page_horizontal_overflow"):
            flags.append(f"page overflow {row['doc_scroll_width']}>{row['vw']}")
        if row.get("offender_count"):
            flags.append(f"{row['offender_count']} unclipped element(s) past the right edge")
        if row.get("exceptions") or row.get("error_alerts"):
            flags.append(f"exceptions={row.get('exceptions')} error_alerts={row.get('error_alerts')}")
        if row.get("inner_scroll_count"):
            flags.append(f"{row['inner_scroll_count']} box(es) scroll sideways inside themselves")
        if row.get("browser_events"):
            flags.append(f"{len(row['browser_events'])} browser event(s)")
        print(f"{row['viewport']:<7} {row['page']:<20} {'no issue found' if not flags else '; '.join(flags)}"
              f"  (main text {row.get('main_text_chars', 0)} chars)")
    if "persistence" in result:
        print("persistence round trip:", "PASS" if result["persistence"]["passed"] else "FAIL")
    print("data/user unchanged:", result["data_user_unchanged"], f"({result['data_user_files']} file(s))")
    print("result:", out / "uat-result.json")
    failed = (not result["data_user_unchanged"]) or (result.get("persistence", {}).get("passed") is False) or any(
        r.get("error") for r in result.get("viewports", {}).get("pages", []))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

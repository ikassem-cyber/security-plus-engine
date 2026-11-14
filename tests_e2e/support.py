"""Shared helpers for the real-browser (Playwright + Chromium) end-to-end suite.

Not a pytest conftest: plain functions/classes used by unittest test cases.

Safety rules enforced here:
  * every server gets its own fresh temporary SPE_DATA_DIR (never data/user/);
  * the server is started through tools/run_web.sh, which binds 127.0.0.1 only;
  * no fixed sleeps: waits use HTTP polling with a deadline (server start) or Playwright auto-waiting/expect.
"""
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ARTIFACTS = REPO / "docs" / "completion" / "browser"
SRC = REPO / "src"
LIB_DIR = Path.home() / ".cache" / "spe-browser-libs" / "root" / "usr" / "lib" / "x86_64-linux-gnu"
DEFAULT_TIMEOUT_MS = 60_000

try:
    from playwright.sync_api import sync_playwright, expect, Error as PlaywrightError
except ImportError:  # the suite skips cleanly without Playwright
    sync_playwright = expect = None
    PlaywrightError = Exception

if str(SRC) not in sys.path:  # the Study Release labels come from the engine's own (Streamlit-free) module
    sys.path.insert(0, str(SRC))
from security_plus_engine import study_release  # noqa: E402

PAGES = ("Dashboard", "Today", "Objective Mastery", "Study", "Adaptive Session", "Adaptive Quiz", "Spaced Review",
         "PBQ Practice", "Mock Exam", "Readiness", "Progress Analytics")
HEADERS = {"Today": "Today's study plan", "Objective Mastery": "Objective mastery"}



def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _ensure_lib_path():
    """Chromium needs libnss3/libnspr4/libasound2 extracted without root (see the browser test report)."""
    if LIB_DIR.is_dir() and str(LIB_DIR) not in os.environ.get("LD_LIBRARY_PATH", ""):
        os.environ["LD_LIBRARY_PATH"] = f"{LIB_DIR}:{os.environ.get('LD_LIBRARY_PATH', '')}".rstrip(":")


class Server:
    """One Streamlit app process on 127.0.0.1:<port> with its own SPE_DATA_DIR."""

    def __init__(self, data_dir=None, port=None, log_name="server", env=None):
        self.env = dict(env or {})  # extra environment for the app (e.g. SPE_STUDY_RELEASE)
        self.data_dir = Path(data_dir) if data_dir else Path(tempfile.mkdtemp(prefix="spe-e2e-data-"))
        self.port = port or free_port()
        self.proc = None
        self.log_name = log_name
        self.log_path = None

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}/"

    def write_json(self, name, value):
        (self.data_dir / name).write_text(json.dumps(value, indent=2), encoding="utf-8")

    def start(self, timeout=120):
        env = {**os.environ, **self.env, "SPE_DATA_DIR": str(self.data_dir)}
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        self.log_path = ARTIFACTS / "logs" / f"{self.log_name}-{self.port}.log"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        log = open(self.log_path, "ab")
        self.proc = subprocess.Popen([str(REPO / "tools" / "run_web.sh"), "--server.port", str(self.port),
                                      "--server.fileWatcherType", "none"],
                                     cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        log.close()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"server exited early (code {self.proc.returncode}); see {self.log_path}")
            try:
                with urllib.request.urlopen(f"{self.url}_stcore/health", timeout=2) as r:
                    if r.status == 200:
                        return self
            except OSError:
                pass
            time.sleep(0.25)  # bounded HTTP health polling while the process starts (not a UI wait)
        raise RuntimeError(f"server did not become healthy in {timeout}s; see {self.log_path}")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            os.killpg(self.proc.pid, signal.SIGTERM)
            try:
                self.proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, signal.SIGKILL)
                self.proc.wait()
        self.proc = None

    def cleanup(self):
        self.stop()
        shutil.rmtree(self.data_dir, ignore_errors=True)


def engine(data_dir):
    """Import the engine in this test process (for answer keys only), pointed at a temp data dir."""
    os.environ["SPE_DATA_DIR"] = str(data_dir)
    import sys
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from security_plus_engine import main, pbq
    return main, pbq


class BrowserCase(unittest.TestCase):
    """Starts Chromium (and, unless an external server is supplied, a private app server) once per class.

    shared_page=False: each test gets a fresh browser context (fresh Streamlit session).
    shared_page=True : one context/page for the whole class, so ordered tests (test_01_, test_02_, ...) continue
                       one learner journey in the same Streamlit session.
    Console errors, page errors, failed requests and HTTP >= 400 responses are captured per test."""

    server = None
    own_server = True
    shared_page = False
    data_dir = None

    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise unittest.SkipTest("playwright is not installed in this interpreter")
        _ensure_lib_path()
        cls._pw = sync_playwright().start()
        try:
            cls.browser = cls._pw.chromium.launch(headless=True)
        except PlaywrightError as exc:
            cls._pw.stop()
            raise unittest.SkipTest(f"Chromium unavailable: {str(exc).splitlines()[0]}")
        try:
            cls.prepare_data()
            if cls.server is None:
                cls.server = Server(data_dir=cls.data_dir, log_name=cls.__name__).start()
            if cls.shared_page:
                cls._new_context(cls)
        except Exception:
            cls.browser.close()
            cls._pw.stop()
            raise

    @classmethod
    def prepare_data(cls):
        """Hook: create cls.data_dir and seed files before the server starts."""
        cls.data_dir = Path(tempfile.mkdtemp(prefix="spe-e2e-data-"))

    @classmethod
    def tearDownClass(cls):
        try:
            if cls.shared_page:
                cls.context.tracing.stop()
                cls.context.close()
        finally:
            try:
                if cls.own_server and cls.server:
                    cls.server.cleanup()
            finally:
                cls.browser.close()
                cls._pw.stop()

    @staticmethod
    def _new_context(target):
        target.context = target.browser.new_context(viewport={"width": 1400, "height": 1000})
        target.context.set_default_timeout(DEFAULT_TIMEOUT_MS)
        expect.set_options(timeout=DEFAULT_TIMEOUT_MS)
        target.context.tracing.start(screenshots=True, snapshots=True)
        target.page = target.context.new_page()
        target._attach(target.page)

    @classmethod
    def _attach(cls, page):
        cls.events = []
        page.on("console", lambda m: cls.events.append(("console", f"{m.type}: {m.text}")) if m.type == "error" else None)
        page.on("pageerror", lambda e: cls.events.append(("console", f"pageerror: {e}")))
        page.on("requestfailed", lambda r: cls.events.append(("network", f"{r.method} {r.url} {r.failure}")))
        page.on("response", lambda r: cls.events.append(("network", f"HTTP {r.status} {r.url}")) if r.status >= 400
                else None)

    def setUp(self):
        if not self.shared_page:
            self._new_context(self)
        self.mark = len(type(self).events)

    @property
    def console(self):
        return [t for k, t in type(self).events[self.mark:] if k == "console"]

    @property
    def failed(self):
        return [t for k, t in type(self).events[self.mark:] if k == "network"]

    def tearDown(self):
        failed = self._outcome_failed()
        name = type(self).__name__ + "." + self._testMethodName
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        try:
            if failed:
                try:
                    self.page.screenshot(path=str(ARTIFACTS / f"FAIL-{name}.png"), full_page=True)
                except PlaywrightError:
                    pass
                trace = str(ARTIFACTS / f"FAIL-{name}.trace.zip")
                if self.shared_page:  # keep the shared trace going: save a chunk-free copy of the run so far
                    self.context.tracing.stop(path=trace)
                    self.context.tracing.start(screenshots=True, snapshots=True)
                else:
                    self.context.tracing.stop(path=trace)
                (ARTIFACTS / f"FAIL-{name}.console.log").write_text(
                    "\n".join(["# console errors"] + self.console + ["# failed requests"] + self.failed), encoding="utf-8")
            elif not self.shared_page:
                self.context.tracing.stop()
        finally:
            if not self.shared_page:
                self.context.close()
        log = ARTIFACTS / "logs" / "console-and-network.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8") as fh:
            for line in self.console:
                fh.write(f"{name}\tconsole\t{line}\n")
            for line in self.failed:
                fh.write(f"{name}\tnetwork\t{line}\n")

    def _outcome_failed(self):
        outcome = getattr(self, "_outcome", None)
        if outcome is None:
            return False
        if getattr(outcome, "errors", None):  # Python <= 3.10: (test, exc_info) pairs collected during the test
            if any(exc for _, exc in outcome.errors):
                return True
        if not getattr(outcome, "success", True):
            return True
        result = getattr(outcome, "result", None)  # Python >= 3.11
        errors = list(getattr(result, "errors", [])) + list(getattr(result, "failures", []))
        return any(test is self for test, _ in errors)

    # --- page helpers ---------------------------------------------------------------------------------------------

    @property
    def main(self):
        return self.page.locator('[data-testid="stMain"]')

    @property
    def sidebar(self):
        return self.page.locator('[data-testid="stSidebar"]')

    def wait_idle(self):
        """Wait until Streamlit has finished the current script run."""
        expect(self.page.locator('[data-testid="stApp"]')).to_be_visible()
        expect(self.page.locator('[data-testid="stApp"][data-test-script-state="running"]')).to_have_count(0)

    def open_app(self, server=None):
        self.page.goto((server or self.server).url)
        expect(self.sidebar.get_by_role("heading", name="Security+ SY0-701")).to_be_visible()
        self.wait_idle()

    def sidebar_text(self, name):
        """The sidebar text of a page: with the Study Release on (the app's default) an experimental page is shown
        as "<name> (experimental)"; the page name itself is unchanged."""
        server_env = getattr(self.server, "env", None) or {}
        on = study_release.enabled({**os.environ, **server_env})
        return study_release.sidebar_label(name) if on else name

    def go(self, name):
        self.sidebar.get_by_text(self.sidebar_text(name), exact=True).click()
        expect(self.main.get_by_role("heading", name=HEADERS.get(name, name), exact=True)).to_be_visible()
        self.wait_idle()

    def no_exception(self):
        expect(self.page.locator('[data-testid="stException"]')).to_have_count(0)

    def assert_clean(self):
        self.assertEqual(self.console, [], "browser console errors")
        self.assertEqual(self.failed, [], "failed network requests")

    def shot(self, name):
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        self.page.screenshot(path=str(ARTIFACTS / f"{name}.png"), full_page=True)

    def click_button(self, name):
        self.main.get_by_role("button", name=name, exact=True).click()

    def radio_group(self, label):
        if isinstance(label, str):
            return self.main.get_by_role("radiogroup", name=label, exact=True)
        return self.main.get_by_role("radiogroup", name=label)

    def pick_radio(self, label, index):
        """Click the index-th option (0-based) of the radio group with this accessible name."""
        self.radio_group(label).locator('[data-testid="stRadioOption"]').nth(index).click()

    def pick_select(self, label, option):
        """Open a Streamlit selectbox by its label and click an option by exact visible text."""
        box = self.main.get_by_role("combobox", name=label)
        box.scroll_into_view_if_needed()  # BR-02: a click that has to auto-scroll first closes react-aria's popover
        self.wait_idle()
        box.click()
        self.page.get_by_role("option", name=option, exact=True).click()
        self.wait_idle()


def snippet(text, minimum=20):
    """The longest run of plain characters in text: survives markdown rendering and HTML escaping."""
    import re
    runs = sorted(re.findall(r"[A-Za-z0-9 ,.()-]+", text or ""), key=len, reverse=True)
    best = runs[0].strip() if runs else ""
    return best if len(best) >= minimum else None

"""Study Release setting (owner approval 2026-11-11; docs/completion/study-release.md). No Streamlit import.

One environment variable, SPE_STUDY_RELEASE, default ON. When ON, the web app:
  * lists the reliable study pages first and the experimental pages after them in the sidebar, marks each experimental
    page "(experimental)" and explains the two groups in a sidebar caption;
  * shows one banner (PAGE_BANNER) at the top of every experimental page and one label (embedded_label) next to each
    experimental figure embedded in a reliable page.
When OFF ("0", "false", "off" or "no", any case), the web app is exactly as it was before this setting existed.

This is labelling and navigation only. Nothing here is read by any calculation: grading, history writers, mastery,
readiness, the review schedule, adaptive selection, the spacing holds and the planner never import this module
(tests/test_study_release.py checks that), so every computed value is the same with the setting ON or OFF.
"""
import os

ENV_VAR = "SPE_STUDY_RELEASE"
OFF_VALUES = frozenset({"0", "false", "off", "no"})

# Page names are exactly web_app.PAGES (unchanged, so links and tests keep working); this only groups them.
RELIABLE_PAGES = ("Study", "Sequential Learning", "Objective Test", "Domain Test", "Mixed Practice", "Custom Quiz",
                  "PBQ Practice", "Mock Exam")
EXPERIMENTAL_PAGES = ("Dashboard", "Today", "Objective Mastery", "Adaptive Session", "Adaptive Quiz", "Spaced Review",
                      "Readiness", "Progress Analytics", "Readiness Tracker", "Study Planner")

# The page the web app opens on when the setting is ON (owner directive 2026-11-12: "Study Release as the default
# landing page"). A reliable page, so the first screen shows no unverified figure. OFF keeps the old first page.
LANDING_PAGE = "Study"

TAG = "EXPERIMENTAL — UNVERIFIED"
SIDEBAR_SUFFIX = " (experimental)"
PAGE_BANNER = (f"**{TAG}** (Study Release). The mastery, adaptive-selection, spaced-review schedule, readiness and "
               "planner calculations on this page have not been independently verified. Do not use its mastery, "
               "readiness, review-due or plan figures to decide what or when to study. Grading, explanations and "
               "your saved answers are not affected.")
SIDEBAR_NOTE = ("**Reliable study** (listed first): " + ", ".join(RELIABLE_PAGES) + " (raw score and review). "
                f"**Experimental — unverified** (marked '{SIDEBAR_SUFFIX.strip()}'): " + ", ".join(EXPERIMENTAL_PAGES) + ". Every page stays available.")


def enabled(environ=None):
    """True unless SPE_STUDY_RELEASE is one of OFF_VALUES. Unset, empty or any other value means ON (the default):
    an unrecognised value errs toward showing the labels."""
    value = (os.environ if environ is None else environ).get(ENV_VAR)
    return value is None or value.strip().lower() not in OFF_VALUES


def is_experimental(page):
    return page in EXPERIMENTAL_PAGES


def sidebar_order(pages):
    """The same page names, reliable first then experimental (each group in its original order). Raises ValueError
    if `pages` and the two groups differ, so a new page cannot silently go unclassified."""
    pages = tuple(pages)
    if sorted(pages) != sorted(RELIABLE_PAGES + EXPERIMENTAL_PAGES) or len(set(pages)) != len(pages):
        raise ValueError("study_release: every page must be classified exactly once as reliable or experimental")
    return tuple(p for p in pages if p in RELIABLE_PAGES) + tuple(p for p in pages if p in EXPERIMENTAL_PAGES)


def sidebar_label(page):
    """The sidebar text for a page: its name, plus SIDEBAR_SUFFIX for an experimental page."""
    return page + SIDEBAR_SUFFIX if is_experimental(page) else page


def embedded_label(what, reliable=None):
    """The one label for an experimental figure inside a reliable page. `what` names the figure; `reliable`
    optionally says what on the same screen IS reliable."""
    text = f"**{TAG}:** {what} is not independently verified; do not use it to decide what or when to study."
    return text + (f" {reliable}" if reliable else "")


# CLI labelling (2026-11-12, closes the Study Release gap "CLI unlabelled"). main.py prints cli_banner(mode) before an
# experimental CLI mode runs; nothing else in the CLI reads the setting, and no calculation does.
CLI_EXPERIMENTAL_MODES = {
    "progress": "--progress", "plan": "--plan", "tracker": "--tracker", "readiness": "--readiness",
    "adaptive_session": "--adaptive-session", "review": "--review", "adaptive": "--adaptive",
}
CLI_BANNER = ("{tag} (Study Release): {flag} uses the mastery, adaptive-selection, spaced-review schedule, readiness "
              "or planner calculations, which have not been independently verified. Do not use its mastery, "
              "readiness, review-due or plan figures to decide what or when to study. Grading, explanations and your "
              "saved answers are not affected. Reliable CLI modes: --study, --lesson, --exercise, --pbq, --mock "
              "(raw score) and the plain quiz.")


def cli_banner(mode, environ=None):
    """The banner line for an experimental CLI mode, or None (reliable mode, or the setting is OFF)."""
    if mode not in CLI_EXPERIMENTAL_MODES or not enabled(environ):
        return None
    return CLI_BANNER.format(tag=TAG, flag=CLI_EXPERIMENTAL_MODES[mode])

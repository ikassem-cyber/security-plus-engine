"""Measured cognitive demand of an assessment item, from its text, independent of its difficulty/type labels.

Phase 2 (Gate 3) found ~600 items labelled "scenario"/"medium" that are one-line recall questions, so labels
overstated applied coverage. This module is a transparent HEURISTIC (not an SME judgement) used by reports:

  recall         short stem with no situation: "Which policy establishes ...?", "What is X called?"
  understanding  short "why/how/difference" stems, or a described situation that only asks to NAME/CLASSIFY it
                 ("... Which vulnerability is this?")
  application    a situation (an actor plus at least one sentence of context, >= 16 words) that asks for a
                 decision, choice or next step
  advanced       an application stem that is long (>= 45 words) with >= 2 constraints, or a hard-labelled
                 application item of >= 30 words with >= 1 constraint (several facts must be weighed)
  practical      PBQs (performance tasks) — reported separately by callers

Every classification returns its reasons so a reviewer can check or override it. Thresholds are calibrated on
sampled items (see tests/test_assessment_demand.py); they are not validated against learner performance.
"""
from __future__ import annotations

import re

LEVELS = ("recall", "understanding", "application", "advanced")
ACTOR = re.compile(r"\b(company|organization|organisation|firm|"
                   r"business|bank|hospital|retailer|team|administrator|admin|analyst|engineer|developer|user|"
                   r"employee|manager|auditor|attacker|vendor|customer|school|agency|startup|provider|technician|"
                   r"architect|officer|ciso|staff|department|lab|server|app|application|network|site|office|"
                   r"breach|incident|scan|assessment|policy|contract|system|device|laptop|login|form|service|asset|appliance|"
                   r"museum|guard|building|facility|warehouse|clinic|university|store|branch|website|database|"
                   r"cluster|workstation|router|firewall|sensor|camera|controller|partner|contractor|tenant|"
                   r"responder|accountant|executive|board|audit|examiner|access point)s?\b", re.I)
SITUATION = re.compile(r"\b(after|during|while|when|suspects?|notices?|discovers?|finds?|reports?|wants?|needs?|"
                       r"plans?|requires?|must|proposes?|is migrating|has|have|shows?|contains?)\b", re.I)
CONSTRAINT = re.compile(r"\b(must|only|without|cannot|can't|but|while|requires?|so that|however|already|still|"
                        r"never|unless|within|no longer|at least|budget|least)\b", re.I)
WHY = re.compile(r"^\s*(why|how does|how do|how is|what is the difference|what distinguishes|explain)\b", re.I)
NAME_IT = re.compile(r"(which|what)\s+(?:[\w-]+\s+){0,4}(is|are)\s+(this|these|being (used|described|shown))\s*\?\s*$|"
                     r"\b(this|these) (is|are) an? example of\b|\bwhat is (this|it) called\b|\bdescribes? (this|it)\b",
                     re.I)
CLASSIFY = re.compile(r"\b(which|what)\s+(?:[\w-]+\s+){0,2}(kind|type|term|category|classification|concept|"
                      r"control type|model|principle|name|label|cadence|level|actor|vulnerability|attack|threat|"
                      r"technique|vector|method|tool|framework|document|agreement|role|description)s?\b(?!\s+should)|"
                      r"\bthis is (which|what|an? )|\b(best|most accurately|correctly) (describes?|classif|categori)|"
                      r"'s what\s*\?\s*$|\b(is|are)\s+(a |an )?(called |known as )?(data )?(what|which)\b[^?]*\?\s*$|"
                      r"\bis which\s*\?\s*$|\bclassified\s*\?\s*$|\b(called|named|known as)\s*\?\s*$",
                      re.I)
DECISION = re.compile(r"\b(BEST|MOST|FIRST|NEXT|should|recommend|choose|select|prioriti[sz]e|address|"
                      r"mitigate|prevent|reduce|respond|protect|meet|satisfy|satisfies|fits|stop|stops|"
                      r"fix|remediate)\b", re.I)
CALC = re.compile(r"(\$\s?\d|\d+(\.\d+)?\s?%|\b(ale|sle|aro|rto|rpo|mttr|mtbf|exposure factor)\b).*"
                  r"\b(what is the|calculate|how much|how many|ale|sle|aro|rto|rpo|mttr|mtbf)\b.*\?", re.I | re.S)


def classify(question) -> tuple[str, list[str]]:
    """(demand level, reasons) for an MCQ-like object with .prompt and .difficulty (or a dict with those keys)."""
    prompt = question["prompt"] if isinstance(question, dict) else question.prompt
    difficulty = question.get("difficulty") if isinstance(question, dict) else getattr(question, "difficulty", None)
    words = len(prompt.split())
    actor = bool(ACTOR.search(prompt))
    situation = bool(SITUATION.search(prompt))
    constraints = len(CONSTRAINT.findall(prompt))
    reasons = [f"{words} words", f"actor={'yes' if actor else 'no'}", f"constraints={constraints}"]
    if WHY.search(prompt) and words < 30:
        return "understanding", reasons + ["asks why/how/difference"]
    if CALC.search(prompt) and words >= 16:  # quantitative risk / recovery calculations apply a formula to figures
        return ("advanced" if difficulty == "hard" else "application"), reasons + ["calculation from given figures"]
    context = len(re.findall(r"[.;:](\s|$)", prompt.rsplit("?", 1)[0])) >= 1  # a sentence of context before the ask
    scenario = actor and (words >= 16 or (words >= 12 and context and DECISION.search(prompt))) \
        and (context or situation)
    if not scenario:
        if words < 16 or not actor:
            return "recall", reasons + ["no situation to analyse"]
        return "understanding", reasons + ["short situation"]
    ask = re.split(r"(?<=[.!])\s+", prompt.strip())[-1]  # the final (question) sentence
    classify_ask = CLASSIFY.search(ask)
    # "BEST fits" stays a decision ("Which approach BEST fits?") unless the thing chosen is a description/label
    describes = re.search(r"\b(describ\w*|classif\w*|categor\w*|label\w*|illustrat\w*|is this|are these|'s what|"
                          r"description)\b", ask, re.I)
    acting = re.search(r"\b(mitigat|prevent|stop|reduce|contain|remediat|respond|protect|fix|address)\w*", ask, re.I)
    if NAME_IT.search(prompt) or (classify_ask and ((describes and not acting) or not DECISION.search(ask))):
        return "understanding", reasons + ["situation only asks to name/classify it"]
    if (words >= 45 and constraints >= 2) or (difficulty == "hard" and words >= 30 and constraints >= 1):
        return "advanced", reasons + ["several constraints to weigh"]
    return "application", reasons + ["situation requires a decision"]


def demand_counts(questions):
    out = {lvl: 0 for lvl in LEVELS}
    for q in questions:
        out[classify(q)[0]] += 1
    return out

#!/usr/bin/env python3
"""
conversation_handlers.py — stand-alone multi-turn reply logic.

Implements the optional `respond()` contract from the challenge brief:

    def respond(state: ConversationState, merchant_message: str) -> dict:
        ...

Handles the five open challenges documented in the brief (and tested by the
replay scenarios):
  1. Auto-reply detection (verbatim repeat + canned-phrase markers)
  2. Explicit intent-transition (commitment -> action, never re-qualify)
  3. Off-topic / curveball (politely redirect back on mission)
  4. Hostile / opt-out (graceful exit + suppression)
  5. Knowing when to stop (back-off / end on repeated non-engagement)

`bot.py` imports the same logic (`handle_reply`) so the live server and this
module stay in sync. This file is kept importable standalone as the submission
tiebreaker artifact.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

AUTO_REPLY_MARKERS = [
    "thank you for contacting", "thank u for contacting", "our team will respond",
    "our team will get back", "we will get back to you shortly",
    "team will respond shortly", "aapki jaankari ke liye bahut-bahut shukriya",
    "automated assistant", "this is an automated", "automatic reply",
]


def is_auto_reply(text: str) -> bool:
    t = text.lower().strip()
    return any(m in t for m in AUTO_REPLY_MARKERS)


def explicit_disengage(text: str) -> bool:
    t = text.lower()
    return any(w in t for w in [
        "stop", "don't message", "dont message", "not interested", "useless",
        "stop sending", "bothering me", "opt out", "unsubscribe", "go away",
        "never contact", "leave me alone", "this is spam", "spam",
    ])


def commit(text: str) -> bool:
    t = text.lower()
    return any(p in t for p in [
        "let's do it", "lets do it", "ok let's", "ok lets", "go ahead", "yes",
        "sure", "do it", "proceed", "please send", "yes please", "definitely",
        "confirm", "lets start", "let's start", "send me", "sure thing",
        "sounds good", "yep", "sign me up", "ok do", "ok", "good idea",
    ])


def off_topic(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in [
        "gst", "tax filing", "accounting", "loan", "visa", "invoice", "hr ",
        "recruitment", "legal", "court",
    ])


def _consecutive_auto_replies(turns: list) -> int:
    msgs = [t.get("msg", "").strip().lower() for t in turns if t.get("from") != "vera"]
    n = 0
    for i in range(len(msgs) - 1, 0, -1):
        if msgs[i] == msgs[i - 1]:
            n += 1
        else:
            break
    return n


def respond(state: Dict[str, Any], merchant_message: str, turn_count: int = 2) -> dict:
    history = state.setdefault("history", [])
    if turn_count and len(history) < turn_count:
        pass
    history.append({"from": "merchant", "msg": merchant_message})

    repeats = _consecutive_auto_replies(history)

    if explicit_disengage(merchant_message):
        if state.get("apologized"):
            return {"action": "end",
                    "rationale": "Merchant confirmed they want to be left alone; closing."}
        state["apologized"] = True
        return {"action": "send",
                "body": "Apologies — I won't message again. You can always restart with 'Hi Vera'. 🙏",
                "cta": "none",
                "rationale": "Acknowledged + opt-out path; conversation closes after this send."}

    if is_auto_reply(merchant_message):
        if repeats >= 3:
            return {"action": "end",
                    "rationale": f"Same auto-reply {repeats + 1}x in a row, no real engagement; closing."}
        if repeats >= 1 or state.get("auto_one"):
            state["auto_one"] = True
            return {"action": "wait", "wait_seconds": 86400,
                    "rationale": "Auto-reply repeated; owner not at phone. Backing off 24h."}
        state["auto_one"] = True
        return {"action": "send",
                "body": "Looks like an auto-reply 😊 When the owner sees this, just reply 'Yes' and I'll take it from there.",
                "cta": "binary_yes_no",
                "rationale": "Detected auto-reply; one explicit prompt to flag it for the owner."}

    if off_topic(merchant_message):
        return {"action": "send",
                "body": "That's outside what I can help with directly — that stays with your CA/advisor. "
                        "Back to what we were on: want me to proceed with the action we discussed?",
                "cta": "binary_yes_no",
                "rationale": "Out-of-scope ask politely declined; redirects to the in-flight action."}

    if commit(merchant_message):
        return {"action": "send",
                "body": "Great — on it. I'm drafting it now (~90 seconds) and will have a ready-to-review "
                        "version back. Reply CONFIRM to push it live for me.",
                "cta": "binary_yes_no",
                "rationale": "Explicit commitment honored; switched from qualifying to action execution."}

    if "?" in merchant_message or merchant_message.strip().lower().startswith(
            ("what", "how", "why", "can", "could")):
        return {"action": "send",
                "body": "Good question. Here's what I'd do: one concrete action this week, and I'll set up "
                        "the two follow-ups so you only review. Want me to start with the first one now?",
                "cta": "binary_yes_no",
                "rationale": "Question answered with a single concrete action plan + low-friction pick."}

    neutral = ["maybe", "not now", "later", "let me think", "i'll let you know",
               "call me", "not sure", "busy", "talk soon", "will check"]
    if any(n in merchant_message.lower() for n in neutral):
        return {"action": "wait", "wait_seconds": 1800,
                "rationale": "Merchant deferred; backing off 30 min."}

    return {"action": "send",
            "body": "Got it. I'll keep this simple: here's the one useful thing I can do today — "
                    "want me to do it now? (YES / STOP)",
            "cta": "binary_yes_no",
            "rationale": "Acknowledged without re-qualifying; single binary decision point."}

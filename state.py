"""
State Manager — tracks what's happening in the conversation at any moment.
Since Telegram bots are stateless, we store state in a simple JSON file.
Think of this as the bot's short-term memory.
"""

import json
import os
from datetime import date
from typing import Optional

STATE_FILE = "state.json"

DEFAULT_STATE = {
    "day_type": None,              # "free" or "tuition" — set each morning
    "plan_approved": False,        # Has today's plan been approved?
    "current_plan": None,          # The actual schedule as a dict
    "calendar_events_pushed": False,
    "waiting_for": None,           # What is the bot currently waiting for from user?
                                   # e.g. "day_type", "plan_approval", "evening_update", "reschedule_reason"
    "pillars_done": {              # Track which pillars completed today
        "r_programming": False,
        "research_paper": False,
        "time_log": False,
        "physical_health": False
    },
    "today": str(date.today()),
    "conversation_history": [],    # Last 10 messages for context
    "reschedule_count": 0,         # How many times rescheduled today (tracked for accountability)
    "evening_reported": False,
}


def load_state() -> dict:
    """Load state from file. If it's a new day, reset daily fields."""
    if not os.path.exists(STATE_FILE):
        save_state(DEFAULT_STATE.copy())
        return DEFAULT_STATE.copy()

    with open(STATE_FILE, 'r') as f:
        state = json.load(f)

    # New day — reset daily fields but keep history
    if state.get("today") != str(date.today()):
        state = DEFAULT_STATE.copy()
        state["today"] = str(date.today())
        save_state(state)

    return state


def save_state(state: dict):
    """Save state to file."""
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)


def get_state(key: str, default=None):
    state = load_state()
    return state.get(key, default)


def set_state(key: str, value):
    state = load_state()
    state[key] = value
    save_state(state)


def add_to_history(role: str, content: str):
    """Add a message to conversation history (keep last 10)."""
    state = load_state()
    history = state.get("conversation_history", [])
    history.append({"role": role, "content": content})
    if len(history) > 10:
        history = history[-10:]
    state["conversation_history"] = history
    save_state(state)


def mark_pillar_done(pillar: str):
    """Mark one of the 4 pillars as complete."""
    state = load_state()
    if pillar in state["pillars_done"]:
        state["pillars_done"][pillar] = True
        save_state(state)


def get_pillars_summary() -> str:
    """Returns a text summary of pillar completion."""
    state = load_state()
    pillars = state["pillars_done"]
    icons = {
        "r_programming": "📊 R Programming",
        "research_paper": "📄 Research Paper",
        "time_log": "⏱ Time Log",
        "physical_health": "🚶 Physical Health"
    }
    lines = []
    for key, label in icons.items():
        status = "✅" if pillars.get(key) else "❌"
        lines.append(f"{status} {label}")
    done = sum(1 for v in pillars.values() if v)
    lines.append(f"\n*{done}/4 pillars done today.*")
    return "\n".join(lines)

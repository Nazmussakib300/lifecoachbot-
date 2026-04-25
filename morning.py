"""
Morning Handler — runs at 8:00 AM every day.
Asks day type, generates plan, sends for approval.
"""

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from utils.state import set_state, load_state
from config import Config
from datetime import date


async def send_morning_brief(bot: Bot, config: Config):
    """Called by scheduler at 8:00 AM Dhaka time."""

    state = load_state()

    # Reset daily state for new day
    set_state("plan_approved", False)
    set_state("current_plan", None)
    set_state("calendar_events_pushed", False)
    set_state("pillars_done", {
        "r_programming": False,
        "research_paper": False,
        "time_log": False,
        "physical_health": False
    })
    set_state("evening_reported", False)
    set_state("reschedule_count", 0)

    today = date.today().strftime("%A, %d %B %Y")

    message = (
        f"🌅 *Good morning. It's {today}.*\n\n"
        f"You have 1 hour before class. Before anything else — what kind of day is today?\n\n"
        f"Answer this so I can build your schedule."
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📚 Free day", callback_data="day_type:free"),
            InlineKeyboardButton("👨‍🏫 Tuition day", callback_data="day_type:tuition"),
        ],
        [
            InlineKeyboardButton("😷 Sick / rest day", callback_data="day_type:sick"),
        ]
    ])

    set_state("waiting_for", "day_type")

    await bot.send_message(
        chat_id=config.TELEGRAM_CHAT_ID,
        text=message,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=keyboard
    )


def format_plan_message(plan: dict) -> str:
    """Format the generated plan into a readable Telegram message."""
    lines = []

    lines.append(f"📋 *TODAY'S MISSION PLAN*")
    lines.append(f"_{plan.get('day_summary', '')}_\n")
    lines.append(f"💬 *Coach:* {plan.get('coach_message', '')}\n")
    lines.append(f"📊 *R Task:* {plan.get('r_task', '')}")
    lines.append(f"🔬 *Research Task:* {plan.get('research_task', '')}\n")
    lines.append("*— SCHEDULE —*")

    pillar_icons = {
        "r_programming": "📊",
        "research_paper": "🔬",
        "physical_health": "💪",
        "time_log": "⏱",
        None: "•"
    }

    schedule = plan.get('schedule', [])
    for slot in schedule:
        icon = pillar_icons.get(slot.get('pillar'), "•")
        time = slot.get('time', '')
        title = slot.get('title', '')
        duration = slot.get('duration_minutes', 0)
        lines.append(f"{icon} `{time}` *{title}* ({duration}min)")
        if slot.get('description'):
            lines.append(f"   _{slot['description']}_")

    lines.append("\n*Does this work? Approve to push to Google Calendar.*")

    return "\n".join(lines)


def format_approval_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Approve — push to Calendar", callback_data="plan:approve"),
            InlineKeyboardButton("✏️ Change something", callback_data="plan:edit"),
        ]
    ])

"""
Evening Check-in Handler — runs at 9:00 PM.
Asks for daily report, grades the day.
"""

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from utils.state import get_state, set_state, get_pillars_summary
from config import Config


async def send_evening_checkin(bot: Bot, config: Config):
    """Called by scheduler at 9:00 PM Dhaka time."""

    already_reported = get_state("evening_reported", False)
    if already_reported:
        return

    pillars_text = get_pillars_summary()
    day_type = get_state("day_type", "unknown")
    plan_approved = get_state("plan_approved", False)

    if not plan_approved:
        # They never even approved a plan today
        message = (
            "🌙 *End of day.*\n\n"
            "You never approved a schedule today. That means you ran the day without a plan.\n\n"
            "*Tell me honestly: what did you actually do today?*\n"
            "R programming? Research? Gym? Study?\n\n"
            "Don't lie. This is between you and your future."
        )
    else:
        message = (
            f"🌙 *End of day report.*\n\n"
            f"{pillars_text}\n\n"
            f"*Now tell me what actually happened today.* Be specific:\n"
            f"— What did you complete?\n"
            f"— What did you skip and why?\n"
            f"— Did you go to the gym?\n\n"
            f"One paragraph. Honest. No excuses dressed up as reasons."
        )

    set_state("waiting_for", "evening_report")

    await bot.send_message(
        chat_id=config.TELEGRAM_CHAT_ID,
        text=message,
        parse_mode=ParseMode.MARKDOWN
    )

"""Command handlers — /start, /help, /status"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from utils.state import get_pillars_summary, get_state, set_state
from config import Config

config = Config()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Triggered by /start — also used to manually trigger morning brief."""
    set_state("waiting_for", "day_type")

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📚 Free day", callback_data="day_type:free"),
            InlineKeyboardButton("👨‍🏫 Tuition day", callback_data="day_type:tuition"),
        ],
        [InlineKeyboardButton("😷 Sick / rest day", callback_data="day_type:sick")]
    ])

    await update.message.reply_text(
        "*Life Coach activated.*\n\nWhat kind of day is today?",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=keyboard
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "*Commands:*\n"
        "/start — Generate today's plan\n"
        "/status — Check today's pillar progress\n"
        "/help — This message\n\n"
        "*During the day, just message me:*\n"
        "• 'Class cancelled' → I reschedule your day\n"
        "• 'R done' → I mark R pillar complete\n"
        "• 'Gym done' → I mark health pillar complete\n"
        "• Anything else → I respond as your coach\n\n"
        "*Every night at 9 PM* — I ask for your daily report.",
        parse_mode=ParseMode.MARKDOWN
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show current pillar completion status."""
    summary = get_pillars_summary()
    plan_approved = get_state("plan_approved", False)
    day_type = get_state("day_type", "Not set")

    status_text = (
        f"📊 *TODAY'S STATUS*\n\n"
        f"Day type: {day_type.title() if day_type else 'Not set'}\n"
        f"Plan pushed to Calendar: {'Yes' if plan_approved else 'No'}\n\n"
        f"{summary}"
    )

    await update.message.reply_text(status_text, parse_mode=ParseMode.MARKDOWN)

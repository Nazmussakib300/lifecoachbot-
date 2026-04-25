"""
Message Handler — handles everything the user types during the day.
Unexpected events, excuses, updates, questions — all land here.
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from utils.state import get_state, set_state, add_to_history, load_state, save_state
from services.gemini_service import chat_response, generate_daily_plan, generate_reschedule
from services.calendar_service import push_schedule_to_calendar
from handlers.morning import format_plan_message, format_approval_keyboard
from config import Config

config = Config()

# Keywords that trigger a reschedule
RESCHEDULE_TRIGGERS = [
    "cancelled", "cancel", "postponed", "moved", "rescheduled",
    "sick", "ill", "unwell", "emergency", "suddenly", "unexpected",
    "free now", "class off", "no class", "lecture cancelled",
    "extra class", "added", "new class"
]

# Keywords that suggest pillar completion
COMPLETION_TRIGGERS = {
    "r_programming": ["finished r", "done r", "completed r", "r done", "r session done", "coded", "r programming done"],
    "research_paper": ["read paper", "research done", "paper done", "read abstract", "google scholar"],
    "physical_health": ["gym done", "went to gym", "finished gym", "walked", "walk done", "exercise done"],
    "time_log": ["logged", "time log done", "wrote log", "tracked time"]
}


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text.strip()
    chat_id = update.effective_chat.id
    waiting_for = get_state("waiting_for")

    # Add to conversation history
    add_to_history("user", user_text)

    # --- HANDLE PLAN EDIT REQUEST ---
    if waiting_for == "plan_edit":
        await handle_plan_edit(update, context, user_text, chat_id)
        return

    # --- HANDLE EVENING REPORT ---
    if waiting_for == "evening_report":
        await handle_evening_report(update, context, user_text, chat_id)
        return

    # --- CHECK FOR RESCHEDULE TRIGGERS ---
    user_lower = user_text.lower()
    if any(trigger in user_lower for trigger in RESCHEDULE_TRIGGERS):
        await handle_reschedule(update, context, user_text, chat_id)
        return

    # --- CHECK FOR PILLAR COMPLETION ---
    for pillar, keywords in COMPLETION_TRIGGERS.items():
        if any(kw in user_lower for kw in keywords):
            await handle_pillar_completion(update, context, user_text, chat_id, pillar)
            return

    # --- GENERAL COACHING RESPONSE ---
    state = load_state()
    history = state.get("conversation_history", [])
    plan = state.get("current_plan")

    context_text = ""
    if plan:
        context_text = f"\nCURRENT PLAN STATUS: Day type = {state.get('day_type')}. Plan approved = {state.get('plan_approved')}."
        pillars = state.get("pillars_done", {})
        done = sum(1 for v in pillars.values() if v)
        context_text += f" Pillars done: {done}/4."

    response = chat_response(config, user_text, history, context_text)
    add_to_history("assistant", response)

    await update.message.reply_text(response, parse_mode=ParseMode.MARKDOWN)


async def handle_plan_edit(update, context, user_text: str, chat_id: int):
    """User wants to modify the generated plan."""
    day_type = get_state("day_type", "free")

    await update.message.reply_text("⚙️ Adjusting your plan...", parse_mode=ParseMode.MARKDOWN)

    try:
        plan = generate_daily_plan(config, day_type, extra_context=f"USER REQUESTED CHANGE: {user_text}")
        set_state("current_plan", plan)

        plan_text = format_plan_message(plan)
        keyboard = format_approval_keyboard()

        await context.bot.send_message(
            chat_id=chat_id,
            text=plan_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=keyboard
        )
        set_state("waiting_for", "plan_approval")

    except Exception as e:
        await update.message.reply_text(f"Error regenerating plan: {e}")


async def handle_reschedule(update, context, user_text: str, chat_id: int):
    """Something unexpected happened — reschedule the remaining day."""
    plan = get_state("current_plan")

    await update.message.reply_text(
        "⚡ *Something changed. Rescheduling your remaining day...*",
        parse_mode=ParseMode.MARKDOWN
    )

    try:
        reschedule_count = get_state("reschedule_count", 0)
        set_state("reschedule_count", reschedule_count + 1)

        result = generate_reschedule(config, plan or {}, user_text)

        # Format revised schedule
        lines = [
            f"🔄 *REVISED SCHEDULE*\n",
            f"💬 _{result.get('coach_message', '')}_\n",
            "*— REMAINING DAY —*"
        ]
        for slot in result.get('revised_schedule', []):
            lines.append(f"• `{slot['time']}` *{slot['title']}* ({slot.get('duration_minutes', 30)}min)")
            if slot.get('description'):
                lines.append(f"  _{slot['description']}_")

        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ Apply to Calendar", callback_data="plan:approve")
        ]])

        # Update the stored plan with revised schedule
        if plan:
            plan['schedule'] = result.get('revised_schedule', plan['schedule'])
            set_state("current_plan", plan)

        await context.bot.send_message(
            chat_id=chat_id,
            text="\n".join(lines),
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=keyboard
        )

    except Exception as e:
        await update.message.reply_text(
            f"Couldn't auto-reschedule: {e}\n\nTell me what changed and I'll guide you manually."
        )


async def handle_pillar_completion(update, context, user_text: str, chat_id: int, pillar: str):
    """User completed one of the 4 pillars."""
    state = load_state()
    state["pillars_done"][pillar] = True
    save_state(state)

    done = sum(1 for v in state["pillars_done"].values() if v)

    pillar_names = {
        "r_programming": "R Programming",
        "research_paper": "Research Paper",
        "physical_health": "Gym / Walk",
        "time_log": "Time Log"
    }
    name = pillar_names.get(pillar, pillar)

    if done == 4:
        msg = f"✅ *{name} — done.*\n\n4/4 pillars complete. That's a full day. Good.\n\nRest tonight. Gym, then sleep. Tomorrow starts at 7:00 AM."
    else:
        remaining = [pillar_names[k] for k, v in state["pillars_done"].items() if not v]
        msg = f"✅ *{name} — done.* {done}/4.\n\nStill need: {', '.join(remaining)}.\n\nKeep going."

    await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN)


async def handle_evening_report(update, context, user_text: str, chat_id: int):
    """Process the evening report."""
    from services.gemini_service import generate_evening_assessment
    state = load_state()
    pillars = state.get("pillars_done", {})

    assessment = generate_evening_assessment(config, user_text, pillars)
    add_to_history("assistant", assessment)

    set_state("evening_reported", True)
    set_state("waiting_for", None)

    await context.bot.send_message(
        chat_id=chat_id,
        text=assessment,
        parse_mode=ParseMode.MARKDOWN
    )

    # Remind about gym → sleep → early wake
    done = sum(1 for v in pillars.values() if v)
    if done >= 3:
        await context.bot.send_message(
            chat_id=chat_id,
            text="💪 *Gym. Then sleep. 7:00 AM tomorrow.* That's the plan.",
            parse_mode=ParseMode.MARKDOWN
        )

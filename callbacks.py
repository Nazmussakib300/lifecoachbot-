"""
Callback Handler — handles all inline keyboard button presses.
When you tap "Approve", "Free day", "Tuition day" etc. — this runs.
"""

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from utils.state import set_state, get_state, load_state
from services.gemini_service import generate_daily_plan
from services.calendar_service import push_schedule_to_calendar
from handlers.morning import format_plan_message, format_approval_keyboard
from config import Config


config = Config()


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()  # Acknowledge button press immediately

    data = query.data

    # --- DAY TYPE SELECTION ---
    if data.startswith("day_type:"):
        day_type = data.split(":")[1]

        if day_type == "sick":
            await query.edit_message_text(
                "😷 Rest day noted. Even on sick days — *one rule*: open R for 15 minutes, nothing more.\n\n"
                "Your body needs rest. Your future needs consistency. 15 minutes. That's the deal.\n\n"
                "Message me when you're feeling better or if anything changes.",
                parse_mode=ParseMode.MARKDOWN
            )
            set_state("day_type", "sick")
            set_state("waiting_for", None)
            return

        set_state("day_type", day_type)
        set_state("waiting_for", "generating_plan")

        await query.edit_message_text(
            f"*{'Free day' if day_type == 'free' else 'Tuition day'} confirmed.*\n\n"
            f"⚙️ Generating your schedule...",
            parse_mode=ParseMode.MARKDOWN
        )

        # Generate the plan
        try:
            plan = generate_daily_plan(config, day_type)
            set_state("current_plan", plan)

            plan_text = format_plan_message(plan)
            keyboard = format_approval_keyboard()

            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=plan_text,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=keyboard
            )
            set_state("waiting_for", "plan_approval")

        except Exception as e:
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=f"⚠️ Error generating plan: {str(e)}\n\nTry sending /start to retry."
            )

    # --- PLAN APPROVAL ---
    elif data == "plan:approve":
        plan = get_state("current_plan")
        if not plan:
            await query.edit_message_text("No plan found. Send /start to regenerate.")
            return

        await query.edit_message_text(
            "✅ *Plan approved. Pushing to Google Calendar...*",
            parse_mode=ParseMode.MARKDOWN
        )

        try:
            day_type = get_state("day_type", "free")
            event_ids = push_schedule_to_calendar(plan['schedule'], config, day_type)
            set_state("calendar_events_pushed", True)
            set_state("plan_approved", True)
            set_state("waiting_for", None)

            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=(
                    f"📅 *{len(event_ids)} events pushed to Google Calendar.*\n\n"
                    f"Your phone will notify you 5 minutes before each block.\n\n"
                    f"*Now go. Class in under an hour. R session first — 30 minutes. Start.*\n\n"
                    f"_Message me anytime something changes._"
                ),
                parse_mode=ParseMode.MARKDOWN
            )

        except Exception as e:
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=(
                    f"⚠️ Calendar push failed: {str(e)}\n\n"
                    f"*But the plan stands.* Screenshot it and follow it manually today.\n"
                    f"Fix the calendar issue later — don't let a technical error become an excuse."
                ),
                parse_mode=ParseMode.MARKDOWN
            )
            set_state("plan_approved", True)
            set_state("waiting_for", None)

    # --- PLAN EDIT ---
    elif data == "plan:edit":
        await query.edit_message_text(
            "What do you want to change? Tell me specifically.\n\n"
            "Example: _'Move R session to 7pm'_ or _'I have tuition at 3pm not 4pm'_",
            parse_mode=ParseMode.MARKDOWN
        )
        set_state("waiting_for", "plan_edit")

    # --- PILLAR DONE BUTTONS ---
    elif data.startswith("pillar:"):
        pillar = data.split(":")[1]
        state = load_state()
        state["pillars_done"][pillar] = True
        from utils.state import save_state
        save_state(state)

        pillar_names = {
            "r_programming": "R Programming",
            "research_paper": "Research Paper",
            "physical_health": "Gym / Walk",
            "time_log": "Time Log"
        }
        name = pillar_names.get(pillar, pillar)
        done = sum(1 for v in state["pillars_done"].values() if v)

        responses = {
            1: f"✅ *{name} done.* {4-done} pillars left. Don't stop.",
            2: f"✅ *{name} done.* Halfway. Keep going.",
            3: f"✅ *{name} done.* One left. Finish it.",
            4: f"✅ *{name} done.* 4/4. That's a complete day. Good. Do it again tomorrow."
        }

        await query.edit_message_text(
            responses.get(done, f"✅ {name} done."),
            parse_mode=ParseMode.MARKDOWN
        )

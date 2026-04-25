"""
Google Calendar Service — pushes approved schedule as real calendar events.
Each event gets a reminder notification on your phone automatically.
"""

import os
import json
from datetime import datetime, date, timedelta
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/calendar']

# Color mapping for Google Calendar
CALENDAR_COLORS = {
    "blue": "9",       # Blueberry — classes, study
    "green": "10",     # Sage — R programming
    "red": "11",       # Tomato — research paper
    "yellow": "5",     # Banana — tuition
    "graphite": "8",   # Graphite — rest, sleep
    "purple": "3",     # Grape — gym
}

PILLAR_COLORS = {
    "r_programming": "10",     # Green
    "research_paper": "11",    # Red
    "physical_health": "3",    # Purple (gym)
    "time_log": "5",           # Yellow
    None: "8"                  # Graphite for neutral
}


def get_calendar_service(credentials_file: str, token_file: str):
    """Authenticate and return Google Calendar service."""
    creds = None

    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_file, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_file, 'w') as f:
            f.write(creds.to_json())

    return build('calendar', 'v3', credentials=creds)


def push_schedule_to_calendar(schedule: list, config, day_type: str) -> list:
    """
    Push all approved schedule items to Google Calendar.
    Returns list of created event IDs.
    """
    service = get_calendar_service(config.GOOGLE_CREDENTIALS_FILE, config.GOOGLE_TOKEN_FILE)
    today = date.today()
    created_events = []

    # First delete any existing events we created today (avoid duplicates on reschedule)
    _delete_todays_coached_events(service, config.GOOGLE_CALENDAR_ID, today)

    for slot in schedule:
        try:
            start_time = _parse_time(slot['time'], today)
            duration = slot.get('duration_minutes', 30)
            end_time = start_time + timedelta(minutes=duration)

            color_id = PILLAR_COLORS.get(slot.get('pillar'), "8")

            event = {
                'summary': slot['title'],
                'description': slot.get('description', '') + '\n\n[Life Coach Bot]',
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': 'Asia/Dhaka',
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'Asia/Dhaka',
                },
                'colorId': color_id,
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'popup', 'minutes': 5},   # 5 min before on phone
                    ],
                },
                # Tag our events so we can delete them on reschedule
                'extendedProperties': {
                    'private': {
                        'life_coach_bot': 'true',
                        'day_type': day_type
                    }
                }
            }

            created = service.events().insert(
                calendarId=config.GOOGLE_CALENDAR_ID,
                body=event
            ).execute()

            created_events.append(created['id'])

        except Exception as e:
            print(f"Failed to create event for {slot.get('title', '?')}: {e}")

    return created_events


def _delete_todays_coached_events(service, calendar_id: str, today: date):
    """Delete all events tagged by this bot for today (used before rescheduling)."""
    start = datetime.combine(today, datetime.min.time()).isoformat() + 'Z'
    end = datetime.combine(today, datetime.max.time()).isoformat() + 'Z'

    events_result = service.events().list(
        calendarId=calendar_id,
        timeMin=start,
        timeMax=end,
        privateExtendedProperty='life_coach_bot=true'
    ).execute()

    for event in events_result.get('items', []):
        try:
            service.events().delete(calendarId=calendar_id, eventId=event['id']).execute()
        except Exception:
            pass


def _parse_time(time_str: str, today: date) -> datetime:
    """Parse 'HH:MM' string into a datetime object for today."""
    hour, minute = map(int, time_str.split(':'))
    return datetime.combine(today, datetime.min.time().replace(hour=hour, minute=minute))


def push_single_event(title: str, description: str, time_str: str,
                      duration_minutes: int, color: str, config) -> str:
    """Push a single event — used for quick additions during the day."""
    service = get_calendar_service(config.GOOGLE_CREDENTIALS_FILE, config.GOOGLE_TOKEN_FILE)
    today = date.today()
    start_time = _parse_time(time_str, today)
    end_time = start_time + timedelta(minutes=duration_minutes)

    event = {
        'summary': title,
        'description': description + '\n\n[Life Coach Bot]',
        'start': {'dateTime': start_time.isoformat(), 'timeZone': 'Asia/Dhaka'},
        'end': {'dateTime': end_time.isoformat(), 'timeZone': 'Asia/Dhaka'},
        'colorId': CALENDAR_COLORS.get(color, "8"),
        'reminders': {'useDefault': False, 'overrides': [{'method': 'popup', 'minutes': 5}]},
        'extendedProperties': {'private': {'life_coach_bot': 'true'}}
    }

    created = service.events().insert(calendarId=config.GOOGLE_CALENDAR_ID, body=event).execute()
    return created['id']

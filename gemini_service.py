import os
from groq import Groq
from config import Config
from datetime import date
import json

def get_client(config):
    return Groq(api_key=os.getenv("GROQ_API_KEY"))

def build_profile_context(config):
    return f"""You are a ruthless zero-tolerance life coach for a 3rd year BSc Agriculture student in Bangladesh. CGPA 3.67. Lives in hostel. Tutors some days. Wants to publish research paper, master R programming, work abroad. Gym at night to sleep early and wake at 7am. Drill sergeant style - no excuses accepted. Today: {date.today().strftime("%A, %d %B %Y")}"""

def generate_daily_plan(config, day_type, extra_context=""):
    client = get_client(config)
    r_tasks = ["Practice vectors and basic operations","Work with data frames - create, filter, add columns","Import CSV with read.csv(), explore with head() str() summary()","Basic ggplot2 - one bar chart one scatter plot","Write for loop and if else statement","Use dplyr - filter() select() mutate()","Explore iris dataset - summarize and plot","Handle missing values - is.na() na.omit()"]
    research_tasks = ["Search Google Scholar for plant breeding Bangladesh - read 2 abstracts","Find 1 recent thesis in genetics in your university database","Write 3 bullet points on what research question you want to answer","Read one CIMMYT or IRRI abstract on wheat or rice breeding","Write half page on why genetics interests you - be honest","Identify one faculty member working on genetics - write their name and research","Read about QTL analysis - write 5 sentence explanation","Search how to write a research proposal - note 3 things learned"]
    today_r = r_tasks[date.today().timetuple().tm_yday % len(r_tasks)]
    today_research = research_tasks[date.today().timetuple().tm_yday % len(research_tasks)]
    prompt = f"""You are a drill sergeant life coach. Generate a daily schedule for a {day_type} day for a Bangladesh agriculture student. Wake 7am, class 9:30am. Must include: R programming 30min (task: {today_r}), research 30min (task: {today_research}), gym 45min at 8pm, meals, study blocks. Return ONLY valid JSON: {{"day_type":"{day_type}","coach_message":"harsh 2 sentence morning message","r_task":"{today_r}","research_task":"{today_research}","day_summary":"one harsh sentence","schedule":[{{"time":"07:00","title":"Wake up","duration_minutes":15,"description":"No phone. Water. Open bot.","pillar":null}}]}}"""
    response = client.chat.completions.create(model="llama-3.3-70b-versatile",messages=[{"role":"user","content":prompt}],max_tokens=2000)
    text = response.choices[0].message.content.strip()
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())

def chat_response(config, user_message, conversation_history, context=""):
    client = get_client(config)
    profile = build_profile_context(config)
    messages = [{"role":"system","content":profile}]
    for m in conversation_history[-6:]:
        messages.append({"role":m["role"],"content":m["content"]})
    messages.append({"role":"user","content":user_message})
    response = client.chat.completions.create(model="llama-3.3-70b-versatile",messages=messages,max_tokens=300)
    return response.choices[0].message.content.strip()

def generate_evening_assessment(config, user_report, pillars_done):
    client = get_client(config)
    done = sum(1 for v in pillars_done.values() if v)
    prompt = f"""Drill sergeant life coach. Student completed {done}/4 pillars today. Their report: {user_report}. Give harsh honest assessment under 200 words: grade A-F, biggest failure, one good thing if any, one specific task for tomorrow morning, one sentence about their future goals."""
    response = client.chat.completions.create(model="llama-3.3-70b-versatile",messages=[{"role":"user","content":prompt}],max_tokens=400)
    return response.choices[0].message.content.strip()

def generate_reschedule(config, original_plan, change_description):
    client = get_client(config)
    from datetime import datetime
    current_time = datetime.now().strftime("%H:%M")
    prompt = f"""Unexpected change: {change_description}. Current time: {current_time}. Reschedule remaining day. Must keep R programming 20min, research 20min, gym 45min if possible. Return ONLY valid JSON: {{"coach_message":"one harsh sentence","revised_schedule":[{{"time":"HH:MM","title":"task","duration_minutes":30,"description":"what to do","pillar":null}}]}}"""
    response = client.chat.completions.create(model="llama-3.3-70b-versatile",messages=[{"role":"user","content":prompt}],max_tokens=1000)
    text = response.choices[0].message.content.strip()
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())

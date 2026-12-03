from datetime import datetime
import json
import os
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

DAYS = [
    "понедельник",
    "вторник",
    "среда",
    "четверг",
    "пятница",
    "суббота",
    "воскресенье",
]

tz_name = os.environ.get("SCHEDULE_TZ", "Asia/Vladivostok")
now = datetime.now(ZoneInfo(tz_name))
today = DAYS[now.weekday()]

with open("schedule.json", "r", encoding="utf-8") as f:
  schedule = json.load(f)

lessons = schedule.get(today, [])

if not lessons:
  text = f"Доброе утро! Сегодня ({now.strftime('%d.%m')}, {today}) пар нет."
else:
  pairs_text = "\n".join(lessons)
  text = (
      f"Доброе утро! Расписание на {today} ({now.strftime('%d.%m')},"
      f" 1ТГ-9-26):\n\n{pairs_text}"
  )

token = os.environ["BOT_TOKEN"]
chat_id = os.environ["CHAT_ID"]
url = f"https://api.telegram.org/bot{token}/sendMessage"
payload = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode(
    "utf-8"
)
urllib.request.urlopen(urllib.request.Request(url, data=payload, method="POST"))

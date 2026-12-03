import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.request
import openpyxl

DAYS = [
    "понедельник",
    "вторник",
    "среда",
    "четверг",
    "пятница",
    "суббота",
    "воскресенье",
]

XLSX_FILE = "Расписание новое.xlsx"
JSON_FILE = "schedule.json"
GROUP_NAME = "1ТГ-9-26"

def extract_file_id(url_or_id: str) -> str:
  s = (url_or_id or "").strip().strip('"').strip("'")
  if not s:
    return ""
  m = re.search(r"/d/([a-zA-Z0-9_-]+)", s)
  if m:
    return m.group(1)
  m = re.search(r"[?&]id=([a-zA-Z0-9_-]+)", s)
  if m:
    return m.group(1)
  return s

def download_from_gdrive(url_or_id: str, dest_path: str = XLSX_FILE) -> None:
  file_id = extract_file_id(url_or_id)
  if not file_id:
    raise ValueError(
        "Секрет GDRIVE_FILE_URL пустой или не задан в GitHub Secrets."
    )

  export_url = (
      f"https://docs.google.com/spreadsheets/d/{file_id}/export?format=xlsx"
  )
  req = urllib.request.Request(
      export_url, headers={"User-Agent": "Mozilla/5.0"}
  )
  try:
    with urllib.request.urlopen(req, timeout=30) as resp:
      content = resp.read()
  except urllib.error.HTTPError as e:
    raise RuntimeError(
        f"Google вернул HTTP {e.code} при скачивании таблицы (id={file_id})."
        " Проверь доступ 'Все, у кого есть ссылка'."
    ) from e

  head = content.lstrip()[:200].lower()
  if b"<!doctype html" in head or b"<html" in head:
    raise RuntimeError(
        "Google вернул HTML-страницу вместо .xlsx. Обычно это значит, что файл"
        " закрыт от доступа по ссылке или требует авторизации."
    )

  Path(dest_path).write_bytes(content)

def clean(val) -> str:
  return str(val).strip() if val is not None else ""

def find_group_col(ws, group_name: str) -> int:
  target = group_name.replace(" ", "").lower()
  for r in range(1, min(10, ws.max_row) + 1):
    for c in range(1, ws.max_column + 1):
      if target in clean(ws.cell(r, c).value).replace(" ", "").lower():
        return c
  raise ValueError(f"Группа '{group_name}' не найдена в шапке таблицы")

def update_schedule_json(
    xlsx_path: str = XLSX_FILE,
    json_path: str = JSON_FILE,
    group_name: str = GROUP_NAME,
) -> dict:
  wb = openpyxl.load_workbook(xlsx_path, data_only=True)
  ws = wb.active
  col = find_group_col(ws, group_name)

  data = {d: [] for d in DAYS}
  r = 1
  while r <= ws.max_row:
    first_cell = clean(ws.cell(r, 1).value).lower()
    matched_day = next((d for d in DAYS if d in first_cell), None)

    if matched_day:
      lessons = []
      pair_num = 1
      cur = r
      while cur <= ws.max_row:
        if cur > r:
          nxt = clean(ws.cell(cur, 1).value).lower()
          if any(d in nxt for d in DAYS):
            break

        subj = clean(ws.cell(cur, col).value)
        room = clean(ws.cell(cur, col + 1).value)
        teacher = clean(ws.cell(cur + 1, col).value) if cur + 1 <= ws.max_row else ""

        if subj or room or teacher:
          parts = [f"{pair_num} пара: {subj}" if subj else f"{pair_num} пара"]
          if room:
            parts.append(f"каб. {room}")
          if teacher:
            parts.append(teacher)
          lessons.append(" | ".join(parts))

        pair_num += 1
        cur += 2

      if lessons:
        data[matched_day] = lessons
      elif not data.get(matched_day):
        data[matched_day] = []
      r = cur
    else:
      r += 1

  Path(json_path).write_text(
      json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
  )
  return data

if __name__ == "__main__":
  gdrive_url = os.environ.get("GDRIVE_FILE_URL", "")
  download_from_gdrive(gdrive_url, XLSX_FILE)
  update_schedule_json(XLSX_FILE, JSON_FILE, GROUP_NAME)
  print(f"Готово: {JSON_FILE} обновлён для {GROUP_NAME}")

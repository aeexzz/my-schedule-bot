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

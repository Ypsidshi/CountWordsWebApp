"""Консольный клиент микросервиса подсчёта частот длин слов.

Примеры:
  python client_console.py --text "Мама мыла раму"
  python client_console.py --file text.txt
  echo "Мама мыла раму" | python client_console.py
Адрес сервиса задаётся параметром --url (по умолчанию http://127.0.0.1:8888).
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any, Dict

from word_length_freq import (ENCODING_ERROR, format_table,
                              use_utf8_for_pipe)


def call_service(base_url: str, text: str, timeout: float = 10.0) -> Dict[str, Any]:
    """Отправляет текст сервису и возвращает разобранный JSON-ответ.

    При ошибке сервиса бросает RuntimeError с текстом ошибки из API.
    """
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/v1/word-lengths",
        data=json.dumps({"text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            message = json.load(exc)["error"]["message"]
        except (ValueError, KeyError):
            message = exc.reason
        raise RuntimeError(f"Сервис вернул ошибку {exc.code}: {message}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Не удалось подключиться к сервису: {exc.reason}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="Клиент сервиса частот длин слов")
    parser.add_argument("--url", default="http://127.0.0.1:8888")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--text", help="анализируемый текст")
    source.add_argument("--file", help="файл с текстом (UTF-8)")
    args = parser.parse_args()

    try:
        if args.text is not None:
            text = args.text
        elif args.file:
            with open(args.file, encoding="utf-8-sig") as f:
                text = f.read()
        else:
            use_utf8_for_pipe()
            text = sys.stdin.read()
    except OSError as exc:
        print(f"Не удалось прочитать файл: {exc}", file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(ENCODING_ERROR, file=sys.stderr)
        return 1

    try:
        data = call_service(args.url, text)
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    table = [(row["length"], row["count"]) for row in data["table"]]
    print(format_table(table))
    return 0


if __name__ == "__main__":
    sys.exit(main())

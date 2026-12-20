"""Микросервис подсчёта частот длин слов на Tornado.

Спецификация API: openapi.yaml (раздаётся по /api/v1/openapi.yaml).
Запуск: python service.py [--host 127.0.0.1] [--port 8888]
"""

import argparse
import json
import os
from typing import Any, Dict, Optional

import tornado.ioloop
import tornado.web

from word_length_freq import word_length_table

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
API_PREFIX = "/api/v1"
MAX_TEXT_CHARS = 1_000_000


class BaseHandler(tornado.web.RequestHandler):
    """Общие функции: JSON-ответы и единый формат ошибок."""

    def write_json(self, payload: Dict[str, Any], status: int = 200) -> None:
        self.set_status(status)
        self.set_header("Content-Type", "application/json; charset=utf-8")
        self.finish(json.dumps(payload, ensure_ascii=False))

    def write_error_json(self, status: int, code: str, message: str) -> None:
        self.write_json({"error": {"code": code, "message": message}}, status)

    def write_error(self, status_code: int, **kwargs: Any) -> None:
        # Ошибки Tornado (404, 405 и т. д.) тоже отдаём в формате API
        code = "not_found" if status_code == 404 else "http_error"
        self.write_error_json(status_code, code, self._reason)


class HealthHandler(BaseHandler):
    def get(self) -> None:
        self.write_json({"status": "ok"})


class WordLengthsHandler(BaseHandler):
    def post(self) -> None:
        content_type = self.request.headers.get("Content-Type", "")
        if not content_type.lower().startswith("application/json"):
            self.write_error_json(415, "unsupported_media_type",
                                  "Content-Type должен быть application/json")
            return
        try:
            body = json.loads(self.request.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
            self.write_error_json(400, "invalid_json", "Тело запроса не является корректным JSON")
            return
        text: Optional[Any] = body.get("text") if isinstance(body, dict) else None
        if not isinstance(text, str):
            self.write_error_json(400, "invalid_text",
                                  "Поле text обязательно и должно быть строкой")
            return
        if len(text) > MAX_TEXT_CHARS:
            self.write_error_json(413, "text_too_long",
                                  f"Длина текста не должна превышать {MAX_TEXT_CHARS} символов")
            return
        table = word_length_table(text)
        self.write_json({
            "total_words": sum(count for _, count in table),
            "table": [{"length": length, "count": count} for length, count in table],
        })


class SpecHandler(tornado.web.RequestHandler):
    def get(self) -> None:
        self.set_header("Content-Type", "application/yaml; charset=utf-8")
        with open(os.path.join(BASE_DIR, "openapi.yaml"), "rb") as f:
            self.finish(f.read())


class IndexHandler(tornado.web.RequestHandler):
    def get(self) -> None:
        self.set_header("Content-Type", "text/html; charset=utf-8")
        with open(os.path.join(BASE_DIR, "web", "index.html"), "rb") as f:
            self.finish(f.read())


ROUTES = [
    (r"/", IndexHandler),
    (API_PREFIX + r"/health", HealthHandler),
    (API_PREFIX + r"/word-lengths", WordLengthsHandler),
    (API_PREFIX + r"/openapi\.yaml", SpecHandler),
]


def make_app() -> tornado.web.Application:
    return tornado.web.Application(ROUTES,
                                   default_handler_class=NotFoundHandler)


class NotFoundHandler(BaseHandler):
    def prepare(self) -> None:
        self.write_error_json(404, "not_found", "Ресурс не найден")


def main() -> None:
    parser = argparse.ArgumentParser(description="Сервис подсчёта частот длин слов")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8888)
    args = parser.parse_args()
    make_app().listen(args.port, address=args.host)
    print(f"Сервис запущен: http://{args.host}:{args.port}/  (спецификация: {API_PREFIX}/openapi.yaml)")
    tornado.ioloop.IOLoop.current().start()


if __name__ == "__main__":
    main()

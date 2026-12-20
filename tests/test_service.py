"""Тесты микросервиса: проверка поведения и соответствия спецификации openapi.yaml."""

import json
import os
import sys

import jsonschema
import yaml
from tornado.testing import AsyncHTTPTestCase

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import service  # noqa: E402

SPEC_PATH = os.path.join(os.path.dirname(__file__), "..", "openapi.yaml")
with open(SPEC_PATH, encoding="utf-8") as f:
    SPEC = yaml.safe_load(f)


def validate(instance, schema_name):
    """Проверяет JSON по схеме из components спецификации."""
    schema = {"$ref": f"#/components/schemas/{schema_name}", "components": SPEC["components"]}
    jsonschema.validate(instance, schema)


class ServiceTest(AsyncHTTPTestCase):
    def get_app(self):
        return service.make_app()

    def post(self, payload, headers=None, raw=None):
        body = raw if raw is not None else json.dumps(payload)
        h = {"Content-Type": "application/json"} if headers is None else headers
        return self.fetch("/api/v1/word-lengths", method="POST", body=body, headers=h)

    def test_health(self):
        r = self.fetch("/api/v1/health")
        self.assertEqual(r.code, 200)
        validate(json.loads(r.body), "Health")

    def test_word_lengths_ok(self):
        r = self.post({"text": "Мама мыла раму, и рама стояла."})
        self.assertEqual(r.code, 200)
        data = json.loads(r.body)
        validate(data, "WordLengthsResponse")
        self.assertEqual(data["total_words"], 6)
        self.assertEqual(data["table"], [{"length": 1, "count": 1},
                                         {"length": 4, "count": 4},
                                         {"length": 6, "count": 1}])

    def test_example_from_spec_matches(self):
        op = SPEC["paths"]["/api/v1/word-lengths"]["post"]
        req = op["requestBody"]["content"]["application/json"]["example"]
        expected = op["responses"]["200"]["content"]["application/json"]["example"]
        self.assertEqual(json.loads(self.post(req).body), expected)

    def test_table_sorted_and_empty_text(self):
        r = self.post({"text": "   !!! "})
        data = json.loads(r.body)
        self.assertEqual(data, {"total_words": 0, "table": []})

    def test_invalid_json(self):
        r = self.post(None, raw="{не json")
        self.assertEqual(r.code, 400)
        data = json.loads(r.body)
        validate(data, "Error")
        self.assertEqual(data["error"]["code"], "invalid_json")

    def test_missing_text(self):
        r = self.post({"txt": "abc"})
        self.assertEqual(r.code, 400)
        self.assertEqual(json.loads(r.body)["error"]["code"], "invalid_text")

    def test_text_not_string(self):
        r = self.post({"text": 123})
        self.assertEqual(r.code, 400)
        validate(json.loads(r.body), "Error")

    def test_body_not_object(self):
        self.assertEqual(self.post(["text"]).code, 400)

    def test_wrong_content_type(self):
        r = self.post(None, headers={"Content-Type": "text/plain"}, raw="abc")
        self.assertEqual(r.code, 415)
        validate(json.loads(r.body), "Error")

    def test_text_too_long(self):
        r = self.post({"text": "а" * (service.MAX_TEXT_CHARS + 1)})
        self.assertEqual(r.code, 413)
        self.assertEqual(json.loads(r.body)["error"]["code"], "text_too_long")

    def test_unknown_path(self):
        r = self.fetch("/api/v1/nothing")
        self.assertEqual(r.code, 404)
        validate(json.loads(r.body), "Error")

    def test_method_not_allowed(self):
        r = self.fetch("/api/v1/word-lengths")
        self.assertEqual(r.code, 405)

    def test_spec_served(self):
        r = self.fetch("/api/v1/openapi.yaml")
        self.assertEqual(r.code, 200)
        self.assertEqual(yaml.safe_load(r.body)["info"]["version"], SPEC["info"]["version"])

    def test_index_page(self):
        r = self.fetch("/")
        self.assertEqual(r.code, 200)
        self.assertIn("text/html", r.headers["Content-Type"])

    def test_spec_paths_match_routes(self):
        routes = {pattern.replace("\\", "") for pattern, _ in service.ROUTES}
        self.assertEqual(set(SPEC["paths"]), routes)

    def test_deeply_nested_json(self):
        r = self.post(None, raw="[" * 100000)
        self.assertEqual(r.code, 400)
        self.assertEqual(json.loads(r.body)["error"]["code"], "invalid_json")

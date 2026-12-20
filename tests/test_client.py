"""Тесты консольного клиента: запуск настоящего сервиса во вспомогательном потоке."""

import asyncio
import os
import subprocess
import sys
import threading
import unittest

import tornado.httpserver
import tornado.ioloop

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import client_console  # noqa: E402
import service  # noqa: E402

CLIENT = os.path.join(os.path.dirname(__file__), "..", "client_console.py")


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ready = threading.Event()

        def run():
            asyncio.set_event_loop(asyncio.new_event_loop())
            server = tornado.httpserver.HTTPServer(service.make_app())
            sockets = tornado.netutil.bind_sockets(0, "127.0.0.1")
            cls.port = sockets[0].getsockname()[1]
            server.add_sockets(sockets)
            cls.loop = tornado.ioloop.IOLoop.current()
            ready.set()
            cls.loop.start()

        cls.thread = threading.Thread(target=run, daemon=True)
        cls.thread.start()
        ready.wait(5)
        cls.url = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.loop.add_callback(cls.loop.stop)
        cls.thread.join(5)

    def test_call_service_ok(self):
        data = client_console.call_service(self.url, "Мама мыла раму, и рама стояла.")
        self.assertEqual(data["total_words"], 6)
        self.assertEqual(data["table"][0], {"length": 1, "count": 1})

    def test_call_service_http_error(self):
        with self.assertRaises(RuntimeError) as ctx:
            client_console.call_service(self.url, "а" * (service.MAX_TEXT_CHARS + 1))
        self.assertIn("413", str(ctx.exception))

    def test_call_service_unreachable(self):
        with self.assertRaises(RuntimeError) as ctx:
            client_console.call_service("http://127.0.0.1:9", "текст", timeout=2)
        self.assertIn("Не удалось подключиться", str(ctx.exception))

    def run_cli(self, *args, stdin=None):
        env = {**os.environ, "PYTHONUTF8": "1"}
        return subprocess.run([sys.executable, CLIENT, *args], input=stdin,
                              capture_output=True, text=True, encoding="utf-8",
                              env=env)

    def test_cli_text_argument(self):
        r = self.run_cli("--url", self.url, "--text", "раз два три")
        self.assertEqual(r.returncode, 0)
        self.assertIn("Всего слов: 3", r.stdout)

    def test_cli_stdin(self):
        r = self.run_cli("--url", self.url, stdin="один два\n")
        self.assertEqual(r.returncode, 0)
        self.assertIn("Всего слов: 2", r.stdout)

    def test_cli_file(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as f:
            f.write("а бв гд")
        try:
            r = self.run_cli("--url", self.url, "--file", f.name)
        finally:
            os.unlink(f.name)
        self.assertEqual(r.returncode, 0)
        self.assertIn("Всего слов: 3", r.stdout)

    def test_cli_missing_file(self):
        r = self.run_cli("--url", self.url, "--file", "no_such_file.txt")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Не удалось прочитать файл", r.stderr)

    def test_cli_wrong_encoding(self):
        import tempfile
        with tempfile.NamedTemporaryFile("wb", delete=False) as f:
            f.write("Мама".encode("cp1251"))
        try:
            r = self.run_cli("--url", self.url, "--file", f.name)
        finally:
            os.unlink(f.name)
        self.assertEqual(r.returncode, 1)
        self.assertIn("UTF-8", r.stderr)

    def test_cli_connection_error_exit_code(self):
        r = self.run_cli("--url", "http://127.0.0.1:9", "--text", "а")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Не удалось подключиться", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)

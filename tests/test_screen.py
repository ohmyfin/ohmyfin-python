"""screen() against a canned answer. A local server stands in for the API: no test calls ohmyfin.ai."""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import ohmyfin
from ohmyfin import Ohmyfin, OhmyfinError

ANSWER = json.loads((Path(__file__).parent / "screen-answer.json").read_text())


class ScreenTest(unittest.TestCase):
    def serve(self, status, body):
        seen = {}

        class Api(BaseHTTPRequestHandler):
            def do_POST(self):
                sent = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                seen.update(path=self.path, key=self.headers["KEY"], agent=self.headers["User-Agent"], body=sent)
                self.send_response(status)
                self.end_headers()
                self.wfile.write((body if isinstance(body, str) else json.dumps(body)).encode())

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Api)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return Ohmyfin(api_key="test-key", base_url=f"http://127.0.0.1:{server.server_port}"), seen

    def test_sends_the_name_and_returns_the_answer_with_its_record(self):
        client, seen = self.serve(200, ANSWER)
        result = client.screen("Example Trading FZE", entity_type="organization", address="Dubai, United Arab Emirates", identifiers=["EXAMPLE-2043118"])

        self.assertEqual(seen["path"], "/api/v5/sanctions/screen")
        self.assertEqual(seen["key"], "test-key")
        self.assertEqual(seen["agent"], f"ohmyfin-python/{ohmyfin.__version__}")
        self.assertEqual(seen["body"], {"name": "Example Trading FZE", "entity_type": "organization", "address": "Dubai, United Arab Emirates", "identifiers": ["EXAMPLE-2043118"]})
        self.assertEqual(result["recommended_action"], "BLOCK")
        self.assertEqual(result["matches"][0]["list_name"], "OFAC: SDN")
        self.assertEqual(result["lists_as_of"]["searched"], 330)
        self.assertEqual(result["report_id"], "SCR-00000123")

    def test_asks_for_a_name_before_it_calls(self):
        client, seen = self.serve(200, ANSWER)
        with self.assertRaisesRegex(ValueError, "name is required"):
            client.screen("")
        self.assertEqual(seen, {})

    def test_a_refused_call_carries_the_apis_own_words(self):
        client, _ = self.serve(401, {"error": "Invalid API key"})
        with self.assertRaises(OhmyfinError) as refused:
            client.screen("Example Trading FZE")
        self.assertEqual((refused.exception.status_code, refused.exception.message), (401, "Invalid API key"))

    def test_a_misspelt_argument_is_refused_before_it_calls(self):
        client, seen = self.serve(200, ANSWER)
        with self.assertRaisesRegex(TypeError, "unexpected keyword argument 'treshold'"):
            client.screen("Example Trading FZE", treshold=0.7)
        self.assertEqual(seen, {})

    def test_a_wrong_argument_carries_the_apis_own_words(self):
        errors = {"threshold": ["The threshold may not be greater than 0.95."]}
        client, _ = self.serve(400, {"errors": errors})
        with self.assertRaises(OhmyfinError) as refused:
            client.screen("Example Trading FZE", threshold=80)
        self.assertEqual((refused.exception.status_code, refused.exception.message, refused.exception.errors), (400, errors["threshold"][0], errors))

    def test_without_an_answer_it_is_an_ohmyfin_error(self):
        no_json, _ = self.serve(200, "<html>Sign in</html>")
        for client in (Ohmyfin(api_key="test-key", base_url="http://127.0.0.1:1"), no_json):
            with self.assertRaisesRegex(OhmyfinError, "^Request failed: ") as refused:
                client.screen("Example Trading FZE")
            self.assertEqual(refused.exception.status_code, 0)


if __name__ == "__main__":
    unittest.main()

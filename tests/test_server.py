import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from html.parser import HTMLParser
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit

from src.server import ShortenerRequestHandler, public_base_url
from src.linear_shortener import shorten as shorten_linear
from src.shortener import shorten


class _LocalLinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.href = None
        self.link_text = ""
        self._capture_link_text = False

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for name, value in attrs:
                if name == "href" and (
                    value.startswith("http://localhost:")
                    or value.startswith("https://")
                ):
                    self.href = value
                    self._capture_link_text = True

    def handle_data(self, data):
        if self._capture_link_text:
            self.link_text += data

    def handle_endtag(self, tag):
        if tag == "a":
            self._capture_link_text = False


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), ShortenerRequestHandler
        )
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()
        cls.port = cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        result = (
            response.status,
            response.getheader("Content-Type"),
            response.getheader("Location"),
            response.read().decode("utf-8"),
        )
        connection.close()
        return result

    def test_a_table_shows_chains_and_expandable_horner_steps(self):
        first_url = "https://example.com/server-table/a"
        second_url = "https://example.com/server-table/i"
        first_code = shorten(first_url)
        second_code = shorten(second_url)

        status, content_type, _, page = self.request("GET", "/table")

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn(first_url, page)
        self.assertIn(second_url, page)
        self.assertIn(first_code, page)
        self.assertIn(second_code, page)
        self.assertIn("→", page)
        self.assertIn("<details>", page)
        self.assertIn("호너 해시 계산 과정", page)

    def test_home_page_has_url_form(self):
        status, content_type, _, page = self.request("GET", "/")

        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn('<form action="/" method="post">', page)
        self.assertIn('name="url"', page)
        self.assertIn("줄이기", page)

    def test_submitting_form_shows_link_and_link_redirects(self):
        url = "https://example.com/server-form/redirect"
        body = urlencode({"url": url})
        status, _, _, page = self.request(
            "POST",
            "/",
            body,
            {"Content-Type": "application/x-www-form-urlencoded"},
        )

        self.assertEqual(status, 200)
        self.assertIn(url, page)
        link_parser = _LocalLinkParser()
        link_parser.feed(page)
        self.assertIsNotNone(link_parser.href)
        self.assertEqual(link_parser.link_text, urlsplit(link_parser.href).path)
        self.assertIn("링크를 열면 원본 주소로 이동합니다.", page)
        short_code = link_parser.href.rsplit("/", 1)[1]
        redirect_status, _, location, _ = self.request("GET", f"/{short_code}")

        self.assertEqual(redirect_status, 302)
        self.assertEqual(location, url)

    def test_json_shorten_api_and_bad_json(self):
        url = "https://example.com/server-api"
        payload = json.dumps({"url": url})
        status, content_type, _, body = self.request(
            "POST",
            "/shorten",
            payload,
            {"Content-Type": "application/json"},
        )

        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        response_payload = json.loads(body)
        self.assertEqual(response_payload["code"], shorten(url))
        self.assertTrue(response_payload["short_url"].endswith(response_payload["code"]))

        bad_status, _, _, bad_body = self.request(
            "POST",
            "/shorten",
            "{",
            {"Content-Type": "application/json"},
        )
        self.assertEqual(bad_status, 400)
        self.assertIn("error", json.loads(bad_body))

    def test_linear_strategy_form_creates_linear_route(self):
        url = "https://example.com/server-linear-form"
        body = urlencode({"url": url, "strategy": "linear"})
        status, _, _, page = self.request(
            "POST",
            "/",
            body,
            {"Content-Type": "application/x-www-form-urlencoded"},
        )

        self.assertEqual(status, 200)
        self.assertIn("선형 탐지", page)
        link_parser = _LocalLinkParser()
        link_parser.feed(page)
        self.assertIsNotNone(link_parser.href)
        short_path = urlsplit(link_parser.href).path
        self.assertEqual(link_parser.link_text, short_path)
        self.assertTrue(short_path.startswith("/linear/"))

        redirect_status, _, location, _ = self.request("GET", short_path)
        self.assertEqual(redirect_status, 302)
        self.assertEqual(location, url)

    def test_linear_strategy_is_visible_on_its_table_page(self):
        url = "https://example.com/server-linear-table"
        shorten_linear(url)

        status, _, _, page = self.request("GET", "/table?strategy=linear")

        self.assertEqual(status, 200)
        self.assertIn("선형 탐지 해시 테이블", page)
        self.assertIn(url, page)
        self.assertIn("탐사 경로", page)

    def test_short_urls_use_codespace_forwarding_host(self):
        with patch.dict(
            "os.environ",
            {
                "CODESPACE_NAME": "example-codespace",
                "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "app.github.dev",
            },
            clear=False,
        ):
            self.assertEqual(
                public_base_url(8000),
                "https://example-codespace-8000.app.github.dev",
            )

    def test_short_urls_fall_back_to_localhost_outside_codespaces(self):
        with patch.dict(
            "os.environ",
            {
                "CODESPACE_NAME": "",
                "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "",
            },
            clear=False,
        ):
            self.assertEqual(public_base_url(8000), "http://localhost:8000")

    def test_unknown_short_code_returns_404(self):
        status, _, _, _ = self.request("GET", "/unknown-code-7")

        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()

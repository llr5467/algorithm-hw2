"""HTTP interface for the in-memory URL shortener."""

import argparse
import json
import os
from collections.abc import Callable
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, quote, unquote, urlsplit

from src.linear_shortener import (
    expand as expand_linear,
    shorten as shorten_linear,
    table_snapshot as linear_table_snapshot,
    url_hash_trace as linear_url_hash_trace,
    url_probe_trace as linear_url_probe_trace,
)
from src.shortener import expand, shorten, table_snapshot, url_hash_trace

_MAX_REQUEST_BYTES = 1_048_576


def public_base_url(port: int) -> str:
    """Return a browser-reachable URL for this server."""
    codespace_name = os.environ.get("CODESPACE_NAME")
    forwarding_domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN")
    if codespace_name and forwarding_domain:
        return f"https://{codespace_name}-{port}.{forwarding_domain}"
    return f"http://localhost:{port}"


def _page(title: str, content: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <style>
    body {{ font: 16px system-ui, sans-serif; line-height: 1.5; margin: 2rem auto; max-width: 1000px; padding: 0 1rem; }}
    input[type=url] {{ box-sizing: border-box; max-width: 42rem; padding: .6rem; width: 100%; }}
    button {{ cursor: pointer; margin-top: .6rem; padding: .55rem 1rem; }}
    nav {{ display: flex; gap: 1rem; margin-bottom: 1.5rem; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #bbb; padding: .6rem; text-align: left; vertical-align: top; }}
    th {{ background: #f2f4f7; width: 7rem; }}
    .chain {{ align-items: stretch; display: flex; gap: .5rem; overflow-x: auto; }}
    .node {{ background: #f8fafc; border: 1px solid #ccd3dc; border-radius: .4rem; flex: 0 0 20rem; overflow-wrap: anywhere; padding: .7rem; }}
    .arrow {{ align-self: center; font-size: 1.5rem; }}
    .empty {{ color: #777; }}
    .trace {{ max-height: 18rem; overflow: auto; }}
    code {{ overflow-wrap: anywhere; }}
  </style>
</head>
<body>
  <nav><a href="/">URL 줄이기</a><a href="/table">개별 체이닝 표</a>
  <a href="/table?strategy=linear">선형 탐지 표</a></nav>
  <main>{content}</main>
</body>
</html>"""


def _home_page() -> str:
    return _page(
        "URL 단축기",
        """<h1>URL 단축기</h1>
<form action="/" method="post">
  <label for="url">단축할 URL</label><br>
  <input id="url" name="url" type="url" placeholder="https://example.com/" required>
  <br><label for="strategy">저장 방식</label>
  <select id="strategy" name="strategy">
    <option value="chaining">개별 체이닝</option>
    <option value="linear">선형 탐지</option>
  </select>
  <br><button type="submit">줄이기</button>
</form>""",
    )


def _result_page(url: str, short_url: str, strategy: str) -> str:
    strategy_label = "선형 탐지" if strategy == "linear" else "개별 체이닝"
    short_path = urlsplit(short_url).path
    return _page(
        "단축 URL 생성 완료",
        "<h1>짧은 링크</h1>"
        f"<p>저장 방식: {strategy_label}</p>"
        f'<p>짧은 경로: <a href="{escape(short_url, quote=True)}">{escape(short_path)}</a></p>'
        "<p>링크를 열면 원본 주소로 이동합니다.</p>"
        f"<p>원본 URL: <code>{escape(url)}</code></p>"
        '<p><a href="/">다른 URL 줄이기</a></p>',
    )


def _table_page(
    strategy: str, short_url_for_code: Callable[[str, str], str]
) -> str:
    if strategy == "linear":
        buckets = linear_table_snapshot()
        hash_trace_for_url = linear_url_hash_trace
    else:
        buckets = table_snapshot()
        hash_trace_for_url = url_hash_trace
    capacity = len(buckets)
    rows = []

    for bucket_index, chain in enumerate(buckets):
        if not chain:
            chain_markup = '<span class="empty">비어 있음</span>'
        else:
            nodes = []
            for node_index, (url, code) in enumerate(chain):
                if strategy == "chaining" and node_index:
                    nodes.append('<span class="arrow" aria-label="next node">→</span>')

                trace_items = []
                for step_number, (character, code_point, previous, current) in enumerate(
                    hash_trace_for_url(url), start=1
                ):
                    shown_character = escape(repr(character))
                    trace_items.append(
                        "<li>"
                        f"<code>h{step_number} = ({previous} × 31 + {code_point}) "
                        f"mod {capacity} = {current}</code> "
                        f"(문자 {shown_character})"
                        "</li>"
                    )

                short_url = short_url_for_code(code, strategy)
                probe_details = ""
                if strategy == "linear":
                    probe_path = " → ".join(
                        str(index) for index in linear_url_probe_trace(url)
                    )
                    probe_details = (
                        f"<p>초기 슬롯: {linear_url_hash_trace(url)[-1][3]}; "
                        f"탐사 경로: {probe_path}</p>"
                    )
                nodes.append(
                    '<article class="node">'
                    f"<p><strong>URL 키</strong><br><code>{escape(url)}</code></p>"
                    f"<p><strong>짧은 코드</strong><br><code>{escape(code)}</code></p>"
                    "<p><strong>짧은 링크</strong><br>"
                    f'<a href="{escape(short_url, quote=True)}">'
                    f"{escape(urlsplit(short_url).path)}</a></p>"
                    "<details><summary>호너 해시 계산 과정</summary>"
                    f"<p>각 단계에서 칸 수 {capacity}로 나눈 나머지를 사용합니다.</p>"
                    f'<ol class="trace">{"".join(trace_items)}</ol>'
                    f"{probe_details}"
                    f"<p>최종 칸: {bucket_index}</p>"
                    "</details>"
                    "</article>"
                )
            chain_markup = f'<div class="chain">{"".join(nodes)}</div>'

        rows.append(
            f"<tr><th scope=\"row\">칸 {bucket_index}</th>"
            f"<td>{chain_markup}</td></tr>"
        )

    table_description = (
        "<p>탐사 경로는 비어 있는 칸을 만날 때까지 한 칸씩 이동합니다.</p>"
        if strategy == "linear"
        else "<p>화살표는 개별 체이닝 연결 리스트의 다음 노드를 가리킵니다.</p>"
    )
    return _page(
        "현재 해시 테이블",
        f"<h1>{'선형 탐지' if strategy == 'linear' else '개별 체이닝'} 해시 테이블</h1>"
        f"<p>칸 수: {capacity}; 항목 수: {sum(len(chain) for chain in buckets)}</p>"
        + table_description
        + f"<table><tbody>{''.join(rows)}</tbody></table>",
    )


class ShortenerRequestHandler(BaseHTTPRequestHandler):
    server_version = "URLShortener/1.0"

    def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status: int, page: str) -> None:
        self._send_bytes(status, "text/html; charset=utf-8", page.encode("utf-8"))

    def _send_json(self, status: int, body: str) -> None:
        self._send_bytes(status, "application/json; charset=utf-8", body.encode("utf-8"))

    def _error_page(self, status: int, message: str) -> None:
        self._send_html(
            status,
            _page(
                "요청 오류",
                f"<h1>요청 오류</h1><p>{escape(message)}</p>"
                '<p><a href="/">폼으로 돌아가기</a></p>',
            ),
        )

    def _short_url(self, code: str, strategy: str = "chaining") -> str:
        port = self.server.server_port
        prefix = "/linear/" if strategy == "linear" else "/"
        return f"{public_base_url(port)}{prefix}{quote(code, safe='')}"

    def _read_body(self) -> bytes:
        content_length = self.headers.get("Content-Length")
        if content_length is None:
            raise ValueError("Content-Length is required")
        try:
            length = int(content_length)
        except ValueError as error:
            raise ValueError("invalid Content-Length") from error
        if length < 0:
            raise ValueError("invalid Content-Length")
        if length > _MAX_REQUEST_BYTES:
            raise OverflowError("request body is too large")
        return self.rfile.read(length)

    @staticmethod
    def _url_and_strategy_from_json(body: bytes) -> tuple[str, str]:
        def object_pairs(pairs):
            return tuple(pairs)

        try:
            payload = json.loads(body.decode("utf-8"), object_pairs_hook=object_pairs)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("request body must be valid JSON") from error
        if not isinstance(payload, tuple):
            raise ValueError('JSON body must be an object containing "url"')

        url_value = None
        found_url = False
        strategy = "chaining"
        found_strategy = False
        for key, value in payload:
            if key == "url":
                if found_url:
                    raise ValueError('JSON body must contain only one "url" field')
                url_value = value
                found_url = True
            elif key == "strategy":
                if found_strategy:
                    raise ValueError('JSON body must contain only one "strategy" field')
                strategy = value
                found_strategy = True
        if not found_url or not isinstance(url_value, str):
            raise ValueError('"url" must be a string')
        if strategy not in ("chaining", "linear"):
            raise ValueError('"strategy" must be "chaining" or "linear"')
        return url_value, strategy

    @staticmethod
    def _url_and_strategy_from_form(body: bytes) -> tuple[str, str]:
        try:
            fields = parse_qsl(
                body.decode("utf-8"), keep_blank_values=True, max_num_fields=100
            )
        except (UnicodeDecodeError, ValueError) as error:
            raise ValueError("form body must be valid URL-encoded text") from error

        url_values = [value for name, value in fields if name == "url"]
        if len(url_values) != 1:
            raise ValueError('form must contain exactly one "url" field')
        strategy_values = [value for name, value in fields if name == "strategy"]
        if len(strategy_values) > 1:
            raise ValueError('form must contain at most one "strategy" field')
        strategy = strategy_values[0] if strategy_values else "chaining"
        if strategy not in ("chaining", "linear"):
            raise ValueError('"strategy" must be "chaining" or "linear"')
        return url_values[0], strategy

    def do_GET(self) -> None:
        parsed_target = urlsplit(self.path)
        path = parsed_target.path
        if path == "/":
            self._send_html(200, _home_page())
            return
        if path == "/table":
            query_fields = parse_qsl(parsed_target.query, keep_blank_values=True)
            strategies = [value for key, value in query_fields if key == "strategy"]
            strategy = strategies[0] if strategies else "chaining"
            if len(strategies) > 1 or strategy not in ("chaining", "linear"):
                self._error_page(400, 'strategy must be "chaining" or "linear"')
                return
            self._send_html(200, _table_page(strategy, self._short_url))
            return
        strategy = "chaining"
        if path.startswith("/linear/"):
            strategy = "linear"
            path = path[len("/linear") :]
        if path.startswith("/") and path.count("/") == 1 and len(path) > 1:
            code = unquote(path[1:])
            try:
                url = expand_linear(code) if strategy == "linear" else expand(code)
            except KeyError:
                self._error_page(404, "Short code not found")
                return
            location = quote(url, safe=":/?#[]@!$&'()*+,;=%")
            self.send_response(302)
            self.send_header("Location", location)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._error_page(404, "Page not found")

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path not in ("/", "/shorten"):
            self._error_page(404, "Page not found")
            return

        try:
            body = self._read_body()
            if path == "/":
                url, strategy = self._url_and_strategy_from_form(body)
            else:
                url, strategy = self._url_and_strategy_from_json(body)
            code = shorten_linear(url) if strategy == "linear" else shorten(url)
        except OverflowError as error:
            self._error_page(413, str(error))
            return
        except (TypeError, ValueError) as error:
            if path == "/shorten":
                self._send_json(
                    400, '{"error":' + json.dumps(str(error), ensure_ascii=False) + "}"
                )
            else:
                self._error_page(400, str(error))
            return

        short_url = self._short_url(code, strategy)
        if path == "/":
            self._send_html(200, _result_page(url, short_url, strategy))
            return

        response_body = (
            '{"code":'
            + json.dumps(code, ensure_ascii=False)
            + ',"short_url":'
            + json.dumps(short_url, ensure_ascii=False)
            + "}"
        )
        self._send_json(200, response_body)


def serve(port: int = 8000) -> None:
    """Run the threaded HTTP server on the requested port."""
    with ThreadingHTTPServer(("", port), ShortenerRequestHandler) as server:
        print(f"Serving URL shortener at {public_base_url(server.server_port)}/")
        server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the URL shortener web server.")
    parser.add_argument("--port", type=int, default=8000)
    arguments = parser.parse_args()
    serve(arguments.port)


if __name__ == "__main__":
    main()

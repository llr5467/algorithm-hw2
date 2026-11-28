import unittest

from src.linear_shortener import expand, shorten, table_snapshot
from src.shortener import expand as expand_chaining


class LinearShortenerTests(unittest.TestCase):
    def test_same_url_returns_same_code_and_expands(self):
        url = "https://example.com/linear/same-url"

        code = shorten(url)

        self.assertEqual(shorten(url), code)
        self.assertEqual(expand(code), url)

    def test_linear_shortener_is_independent_of_chaining_shortener(self):
        url = "https://example.com/linear/independent"
        code = shorten(url)

        self.assertEqual(expand(code), url)
        with self.assertRaises(KeyError):
            expand_chaining(code)
        self.assertTrue(
            any(entry == (url, code) for bucket in table_snapshot() for entry in bucket)
        )

    def test_unknown_code_raises_key_error(self):
        with self.assertRaises(KeyError):
            expand("unknown-linear-code")


if __name__ == "__main__":
    unittest.main()

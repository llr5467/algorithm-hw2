import unittest

from src.shortener import expand, shorten


class ShortenerTests(unittest.TestCase):
    def test_same_url_always_returns_same_code(self):
        url = "https://example.com/issue-4/same"

        first_code = shorten(url)

        self.assertEqual(shorten(url), first_code)
        self.assertEqual(expand(first_code), url)

    def test_different_urls_get_distinct_codes(self):
        first_url = "https://example.com/issue-4/first"
        second_url = "https://example.com/issue-4/second"

        first_code = shorten(first_url)
        second_code = shorten(second_url)

        self.assertNotEqual(first_code, second_code)
        self.assertEqual(expand(first_code), first_url)
        self.assertEqual(expand(second_code), second_url)

    def test_invalid_urls_are_rejected(self):
        invalid_urls = (
            "not a URL",
            "ftp://example.com/resource",
            "https://",
            "http:///missing-host",
            "https://example.com/path\r\nLocation: https://attacker.example/",
        )

        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    shorten(url)

    def test_unknown_code_is_reported_as_not_found(self):
        with self.assertRaises(KeyError):
            expand("ZZZZZZZZZZZZZZZZZZZZZZZZ")


if __name__ == "__main__":
    unittest.main()

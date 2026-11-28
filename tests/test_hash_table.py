import unittest

from src.hash_table import HashTable


class HashTableTests(unittest.TestCase):
    def test_empty_table_returns_none_for_missing_key(self):
        table = HashTable()

        self.assertIsNone(table.get("missing"))

    def test_insert_and_update(self):
        table = HashTable()

        table.set("course", "algorithms")
        self.assertEqual(table.get("course"), "algorithms")

        table.set("course", "data structures")
        self.assertEqual(table.get("course"), "data structures")

    def test_colliding_keys_remain_independently_retrievable(self):
        table = HashTable()

        # "a" and "i" have the same initial bucket under the specified hash.
        table.set("a", "first")
        table.set("i", "second")

        self.assertEqual(table.get("a"), "first")
        self.assertEqual(table.get("i"), "second")

    def test_resize_preserves_existing_entries(self):
        table = HashTable()
        self.assertEqual(table.capacity, 8)

        for number in range(7):
            table.set(f"key-{number}", f"value-{number}")

        self.assertEqual(table.capacity, 16)
        for number in range(7):
            self.assertEqual(table.get(f"key-{number}"), f"value-{number}")


if __name__ == "__main__":
    unittest.main()

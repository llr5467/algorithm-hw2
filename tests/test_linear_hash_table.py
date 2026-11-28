import unittest

from src.linear_hash_table import LinearProbingHashTable


class LinearProbingHashTableTests(unittest.TestCase):
    def test_collisions_probe_sequential_slots(self):
        table = LinearProbingHashTable()
        table.set("a", "first")
        table.set("i", "second")

        self.assertEqual(table.get("a"), "first")
        self.assertEqual(table.get("i"), "second")
        self.assertEqual(table.get_with_probes("i"), ("second", 2))
        self.assertEqual(table.probe_trace("i"), (1, 2))

    def test_deletion_tombstone_keeps_later_colliding_key_reachable(self):
        table = LinearProbingHashTable()
        table.set("a", "first")
        table.set("i", "second")

        table.delete("a")

        self.assertIsNone(table.get("a"))
        self.assertEqual(table.get("i"), "second")
        table.set("q", "third")
        self.assertEqual(table.get("q"), "third")
        self.assertEqual(len(table), 2)

    def test_update_does_not_increase_size(self):
        table = LinearProbingHashTable()
        table.set("key", "before")
        table.set("key", "after")

        self.assertEqual(table.get("key"), "after")
        self.assertEqual(len(table), 1)

    def test_resize_preserves_entries(self):
        table = LinearProbingHashTable()
        for number in range(7):
            table.set(f"key-{number}", f"value-{number}")

        self.assertEqual(table.capacity, 16)
        for number in range(7):
            self.assertEqual(table.get(f"key-{number}"), f"value-{number}")


if __name__ == "__main__":
    unittest.main()

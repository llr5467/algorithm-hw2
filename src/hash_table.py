"""A string-keyed hash table using separate chaining."""


class _Node:
    def __init__(self, key: str, value: str, next_node: "_Node | None" = None) -> None:
        self.key = key
        self.value = value
        self.next = next_node


class HashTable:
    """A hash table with Horner hashing and dynamically resized buckets."""

    _DEFAULT_CAPACITY = 8

    def __init__(
        self, initial_capacity: int = _DEFAULT_CAPACITY, max_load: float | None = 0.75
    ) -> None:
        if isinstance(initial_capacity, bool) or not isinstance(initial_capacity, int):
            raise TypeError("initial_capacity must be an integer")
        if initial_capacity <= 0:
            raise ValueError("initial_capacity must be positive")
        if max_load is not None:
            if isinstance(max_load, bool) or not isinstance(max_load, (int, float)):
                raise TypeError("max_load must be a positive number or None")
            if max_load <= 0:
                raise ValueError("max_load must be positive")

        self._buckets: list[_Node | None] = [None] * initial_capacity
        self._max_load = max_load
        self._size = 0

    @property
    def capacity(self) -> int:
        return len(self._buckets)

    def __len__(self) -> int:
        return self._size

    def items_by_bucket(self) -> tuple[tuple[tuple[str, str], ...], ...]:
        """Return an immutable snapshot of the key/value chains in every bucket."""
        buckets = []
        for bucket in self._buckets:
            entries = []
            node = bucket
            while node is not None:
                entries.append((node.key, node.value))
                node = node.next
            buckets.append(tuple(entries))
        return tuple(buckets)

    def hash_trace(self, key: str) -> tuple[tuple[str, int, int, int], ...]:
        """Return each Horner step as (character, code point, previous, current)."""
        self._validate_key(key)
        value = 0
        steps = []
        for character in key:
            code_point = ord(character)
            previous = value
            value = (value * 31 + code_point) % self.capacity
            steps.append((character, code_point, previous, value))
        return tuple(steps)

    def _bucket_index(self, key: str) -> int:
        return self._index_for(key, self.capacity)

    @staticmethod
    def _index_for(key: str, capacity: int) -> int:
        value = 0
        for character in key:
            value = (value * 31 + ord(character)) % capacity
        return value

    @staticmethod
    def _validate_key(key: str) -> None:
        if not isinstance(key, str):
            raise TypeError("key must be a string")

    def get(self, key: str) -> str | None:
        value, _ = self.get_with_probes(key)
        return value

    def get_with_probes(self, key: str) -> tuple[str | None, int]:
        """Return the value and number of chain nodes compared during lookup."""
        self._validate_key(key)
        node = self._buckets[self._bucket_index(key)]
        probes = 0
        while node is not None:
            probes += 1
            if node.key == key:
                return node.value, probes
            node = node.next
        return None, probes

    def set(self, key: str, value: str) -> None:
        self._validate_key(key)
        if not isinstance(value, str):
            raise TypeError("value must be a string")

        index = self._bucket_index(key)
        node = self._buckets[index]
        while node is not None:
            if node.key == key:
                node.value = value
                return
            node = node.next

        self._buckets[index] = _Node(key, value, self._buckets[index])
        self._size += 1
        if self._max_load is not None and self._size > self.capacity * self._max_load:
            self._resize()

    def delete(self, key: str) -> None:
        self._validate_key(key)
        index = self._bucket_index(key)
        node = self._buckets[index]
        previous = None

        while node is not None:
            if node.key == key:
                if previous is None:
                    self._buckets[index] = node.next
                else:
                    previous.next = node.next
                self._size -= 1
                return
            previous = node
            node = node.next

        raise KeyError(key)

    def _resize(self) -> None:
        new_capacity = self.capacity * 2
        new_buckets: list[_Node | None] = [None] * new_capacity

        for bucket in self._buckets:
            node = bucket
            while node is not None:
                next_node = node.next
                index = self._index_for(node.key, new_capacity)
                node.next = new_buckets[index]
                new_buckets[index] = node
                node = next_node

        self._buckets = new_buckets

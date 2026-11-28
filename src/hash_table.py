"""A string-keyed hash table using separate chaining."""


class _Node:
    def __init__(self, key: str, value: str, next_node: "_Node | None" = None) -> None:
        self.key = key
        self.value = value
        self.next = next_node


class HashTable:
    """A hash table with Horner hashing and dynamically resized buckets."""

    _INITIAL_CAPACITY = 8
    _LOAD_FACTOR_NUMERATOR = 3
    _LOAD_FACTOR_DENOMINATOR = 4

    def __init__(self) -> None:
        self._buckets: list[_Node | None] = [None] * self._INITIAL_CAPACITY
        self._size = 0

    @property
    def capacity(self) -> int:
        return len(self._buckets)

    def __len__(self) -> int:
        return self._size

    def _bucket_index(self, key: str) -> int:
        value = 0
        for character in key:
            value = (value * 31 + ord(character)) % self.capacity
        return value

    @staticmethod
    def _validate_key(key: str) -> None:
        if not isinstance(key, str):
            raise TypeError("key must be a string")

    def get(self, key: str) -> str | None:
        self._validate_key(key)
        node = self._buckets[self._bucket_index(key)]
        while node is not None:
            if node.key == key:
                return node.value
            node = node.next
        return None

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
        if (
            self._size * self._LOAD_FACTOR_DENOMINATOR
            > self.capacity * self._LOAD_FACTOR_NUMERATOR
        ):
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
                index = 0
                for character in node.key:
                    index = (index * 31 + ord(character)) % new_capacity
                node.next = new_buckets[index]
                new_buckets[index] = node
                node = next_node

        self._buckets = new_buckets

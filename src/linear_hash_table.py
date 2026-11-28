"""A string-keyed hash table using linear probing."""


class _Entry:
    def __init__(self, key: str, value: str) -> None:
        self.key = key
        self.value = value


class LinearProbingHashTable:
    """A Horner-hashed open-addressing table with tombstones and resizing."""

    _DEFAULT_CAPACITY = 8
    _TOMBSTONE = object()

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

        self._slots: list[_Entry | object | None] = [None] * initial_capacity
        self._max_load = max_load
        self._size = 0
        self._tombstones = 0

    @property
    def capacity(self) -> int:
        return len(self._slots)

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _validate_key(key: str) -> None:
        if not isinstance(key, str):
            raise TypeError("key must be a string")

    @staticmethod
    def _validate_value(value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("value must be a string")

    @staticmethod
    def _home_index(key: str, capacity: int) -> int:
        value = 0
        for character in key:
            value = (value * 31 + ord(character)) % capacity
        return value

    def _locate(self, key: str) -> tuple[int | None, int | None]:
        first_tombstone = None
        start = self._home_index(key, self.capacity)

        for offset in range(self.capacity):
            index = (start + offset) % self.capacity
            entry = self._slots[index]
            if entry is None:
                return None, first_tombstone if first_tombstone is not None else index
            if entry is self._TOMBSTONE:
                if first_tombstone is None:
                    first_tombstone = index
                continue
            if isinstance(entry, _Entry) and entry.key == key:
                return index, index

        return None, first_tombstone

    def get(self, key: str) -> str | None:
        value, _ = self.get_with_probes(key)
        return value

    def get_with_probes(self, key: str) -> tuple[str | None, int]:
        """Return the value and number of slots inspected during lookup."""
        self._validate_key(key)
        start = self._home_index(key, self.capacity)

        for offset in range(self.capacity):
            index = (start + offset) % self.capacity
            entry = self._slots[index]
            if entry is None:
                return None, offset + 1
            if entry is self._TOMBSTONE:
                continue
            if isinstance(entry, _Entry) and entry.key == key:
                return entry.value, offset + 1
        return None, self.capacity

    def set(self, key: str, value: str) -> None:
        self._validate_key(key)
        self._validate_value(value)

        existing_index, insertion_index = self._locate(key)
        if existing_index is not None:
            entry = self._slots[existing_index]
            if isinstance(entry, _Entry):
                entry.value = value
                return

        if self._max_load is not None and (self._size + 1) > self.capacity * self._max_load:
            self._resize()
            _, insertion_index = self._locate(key)
        elif insertion_index is None:
            self._resize()
            _, insertion_index = self._locate(key)

        if insertion_index is None:
            raise RuntimeError("hash table has no available slot after resizing")
        if self._slots[insertion_index] is self._TOMBSTONE:
            self._tombstones -= 1
        self._slots[insertion_index] = _Entry(key, value)
        self._size += 1

    def delete(self, key: str) -> None:
        self._validate_key(key)
        existing_index, _ = self._locate(key)
        if existing_index is None:
            raise KeyError(key)
        self._slots[existing_index] = self._TOMBSTONE
        self._size -= 1
        self._tombstones += 1

    def items_by_bucket(self) -> tuple[tuple[tuple[str, str], ...], ...]:
        """Return an immutable snapshot with one item per occupied slot."""
        buckets = []
        for slot in self._slots:
            if isinstance(slot, _Entry):
                buckets.append(((slot.key, slot.value),))
            else:
                buckets.append(())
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

    def probe_trace(self, key: str) -> tuple[int, ...]:
        """Return the slot indices inspected while locating an existing key."""
        self._validate_key(key)
        start = self._home_index(key, self.capacity)
        positions = []
        for offset in range(self.capacity):
            index = (start + offset) % self.capacity
            positions.append(index)
            entry = self._slots[index]
            if entry is None:
                break
            if isinstance(entry, _Entry) and entry.key == key:
                break
        return tuple(positions)

    def _resize(self) -> None:
        old_slots = self._slots
        self._slots = [None] * (self.capacity * 2)
        self._size = 0
        self._tombstones = 0

        for entry in old_slots:
            if isinstance(entry, _Entry):
                _, insertion_index = self._locate(entry.key)
                if insertion_index is None:
                    raise RuntimeError("resized hash table has no available slot")
                self._slots[insertion_index] = entry
                self._size += 1

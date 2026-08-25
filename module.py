"""
Persistent priority queue implementation.

The queue stores items in a JSON file and keeps two in-memory heaps for fast
min/max access. Each item has a unique string id, an integer/float priority,
and an arbitrary JSON-serializable value.
"""

from __future__ import annotations

import heapq
import json
import os
import uuid
from dataclasses import dataclass
from itertools import count
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


_MISSING = object()


@dataclass
class QueueItem:
    id: str
    priority: float
    value: Any

    def to_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "priority": self.priority, "value": self.value}


class PersistentPriorityQueue:
    """A file-backed priority queue with insert, extract, peek, update, delete."""

    def __init__(self, storage_path: str = "priority_queue.json") -> None:
        self.storage_path = Path(storage_path)
        self._items: Dict[str, QueueItem] = {}
        self._min_heap: List[Tuple[float, int, str]] = []
        self._max_heap: List[Tuple[float, int, str]] = []
        self._sequence = count()
        self._load()

    def insert(self, item_id: str, priority: float, value: Any) -> QueueItem:
        """Insert a new item.

        Raises ValueError if item_id already exists.
        """
        item_id = str(item_id)
        if item_id in self._items:
            raise ValueError(f"item_id already exists: {item_id}")

        item = QueueItem(id=item_id, priority=priority, value=value)
        self._items[item.id] = item
        self._push(item)
        self._persist()
        return item

    def extract_min(self) -> Optional[Dict[str, Any]]:
        """Remove and return the item with the lowest priority."""
        item = self._pop_valid(self._min_heap, is_max_heap=False)
        if item is None:
            return None

        del self._items[item.id]
        self._persist()
        return item.to_dict()

    def extract_max(self) -> Optional[Dict[str, Any]]:
        """Remove and return the item with the highest priority."""
        item = self._pop_valid(self._max_heap, is_max_heap=True)
        if item is None:
            return None

        del self._items[item.id]
        self._persist()
        return item.to_dict()

    def peek(self, mode: str = "min") -> Optional[Dict[str, Any]]:
        """Return the min or max item without removing it.

        mode must be either "min" or "max".
        """
        if mode == "min":
            item = self._peek_valid(self._min_heap, is_max_heap=False)
        elif mode == "max":
            item = self._peek_valid(self._max_heap, is_max_heap=True)
        else:
            raise ValueError('mode must be either "min" or "max"')

        return None if item is None else item.to_dict()

    def update(
        self,
        item_id: str,
        priority: Optional[float] = None,
        value: Any = _MISSING,
    ) -> Dict[str, Any]:
        """Update an existing item's priority and/or value.

        Omit value to keep the stored value unchanged. Pass value=None when the
        stored value should explicitly become None.
        """
        item_id = str(item_id)
        if item_id not in self._items:
            raise KeyError(f"item_id not found: {item_id}")

        item = self._items[item_id]
        if priority is not None:
            item.priority = priority
        if value is not _MISSING:
            item.value = value

        self._push(item)
        self._persist()
        return item.to_dict()

    def delete(self, item_id: str) -> Dict[str, Any]:
        """Delete an item by id and return it."""
        item_id = str(item_id)
        if item_id not in self._items:
            raise KeyError(f"item_id not found: {item_id}")

        item = self._items.pop(item_id)
        self._persist()
        return item.to_dict()

    def is_empty(self) -> bool:
        """Return True when the queue has no items."""
        return not self._items

    def __len__(self) -> int:
        return len(self._items)

    def _load(self) -> None:
        if not self.storage_path.exists():
            return

        with self.storage_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        for record in data.get("items", []):
            item = QueueItem(
                id=str(record["id"]),
                priority=record["priority"],
                value=record.get("value"),
            )
            self._items[item.id] = item
            self._push(item)

    def _persist(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        data = {"items": [item.to_dict() for item in self._items.values()]}

        temp_path = self.storage_path.with_name(
            f".{self.storage_path.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp"
        )
        try:
            with temp_path.open("w", encoding="utf-8") as file:
                json.dump(data, file, indent=2, sort_keys=True)
                file.write("\n")
            os.replace(temp_path, self.storage_path)
        except Exception:
            try:
                os.unlink(temp_path)
            except FileNotFoundError:
                pass
            raise

    def _push(self, item: QueueItem) -> None:
        seq = next(self._sequence)
        heapq.heappush(self._min_heap, (item.priority, seq, item.id))
        heapq.heappush(self._max_heap, (-item.priority, seq, item.id))

    def _peek_valid(
        self, heap: List[Tuple[float, int, str]], *, is_max_heap: bool
    ) -> Optional[QueueItem]:
        while heap:
            priority, _, item_id = heap[0]
            item = self._items.get(item_id)
            expected_priority = -priority if is_max_heap else priority
            if item is not None and item.priority == expected_priority:
                return item
            heapq.heappop(heap)
        return None

    def _pop_valid(
        self, heap: List[Tuple[float, int, str]], *, is_max_heap: bool
    ) -> Optional[QueueItem]:
        item = self._peek_valid(heap, is_max_heap=is_max_heap)
        if item is None:
            return None
        heapq.heappop(heap)
        return item


def build_queue(
    items: Iterable[Tuple[str, float, Any]],
    storage_path: str = "priority_queue.json",
) -> PersistentPriorityQueue:
    """Convenience helper for creating a persisted queue from an iterable."""
    queue = PersistentPriorityQueue(storage_path)
    for item_id, priority, value in items:
        queue.insert(item_id, priority, value)
    return queue


if __name__ == "__main__":
    queue = PersistentPriorityQueue("priority_queue.json")
    queue.insert("email:1", 3, {"subject": "Welcome"})
    queue.insert("email:2", 1, {"subject": "Password reset"})
    print("peek min:", queue.peek("min"))
    print("extract min:", queue.extract_min())
    print("is empty:", queue.is_empty())

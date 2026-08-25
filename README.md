# Persistent Priority Queue

This project implements a file-backed priority queue in Python. The main implementation is in `module.py`, as required by the assignment.

## Implementation Note

`PersistentPriorityQueue` stores queue state in a JSON file and reloads it when the queue is created again. In memory, it keeps two heaps:

- a min-heap for `peek("min")` and `extract_min`
- a max-heap, implemented with negated priorities, for `peek("max")` and `extract_max`

Items are also stored in a dictionary by `item_id`, which makes `update` and `delete` straightforward. Heap entries are lazily discarded when they become stale after updates or deletes. The JSON file is written through a temporary file and atomically replaced to reduce the chance of corrupting persisted state during writes.

## Supported Operations

- `insert(item_id, priority, value)`
- `extract_min()`
- `extract_max()`
- `peek(mode="min")`
- `update(item_id, priority=None, value=<omitted>)`
- `delete(item_id)`
- `is_empty()`

## Example

```python
from module import PersistentPriorityQueue

queue = PersistentPriorityQueue("queue.json")
queue.insert("task-1", 5, "Generate report")
queue.insert("task-2", 1, "Send urgent alert")

print(queue.peek("min"))
print(queue.extract_min())
queue.update("task-1", priority=0, value="Generate report now")
print(queue.extract_max())
print(queue.is_empty())
```

## Running Tests

```bash
python -m unittest test_module.py
```

## Real-World Use Cases

Priority queues are commonly used in:

- operating system schedulers, where high-priority processes run first
- job queues and background workers, where urgent jobs should be handled before routine jobs
- graph algorithms such as Dijkstra's shortest path and A* search
- event simulation systems, where the next event is selected by timestamp
- customer support or incident response systems, where severity controls processing order

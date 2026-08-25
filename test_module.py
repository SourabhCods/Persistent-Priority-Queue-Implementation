import unittest
import uuid
from pathlib import Path

from module import PersistentPriorityQueue


class PersistentPriorityQueueTests(unittest.TestCase):
    def setUp(self):
        self.test_storage_dir = Path(".test_storage")
        self.test_storage_dir.mkdir(exist_ok=True)
        self.storage_file = self.test_storage_dir / f"queue-{uuid.uuid4().hex}.json"
        self.storage_path = str(self.storage_file)

    def tearDown(self):
        for path in self.test_storage_dir.glob(f".{self.storage_file.name}.*.tmp"):
            path.unlink(missing_ok=True)
        self.storage_file.unlink(missing_ok=True)

    def test_insert_peek_and_extract_min(self):
        queue = PersistentPriorityQueue(self.storage_path)
        queue.insert("a", 10, "low urgency")
        queue.insert("b", 1, "high urgency")

        self.assertEqual(queue.peek("min")["id"], "b")
        self.assertEqual(queue.extract_min()["id"], "b")
        self.assertEqual(queue.extract_min()["id"], "a")
        self.assertTrue(queue.is_empty())

    def test_extract_max(self):
        queue = PersistentPriorityQueue(self.storage_path)
        queue.insert("a", 10, "largest")
        queue.insert("b", 1, "smallest")

        self.assertEqual(queue.peek("max")["id"], "a")
        self.assertEqual(queue.extract_max()["id"], "a")
        self.assertEqual(queue.extract_max()["id"], "b")

    def test_update_priority_and_value(self):
        queue = PersistentPriorityQueue(self.storage_path)
        queue.insert("a", 10, "old")
        queue.insert("b", 5, "middle")

        updated = queue.update("a", priority=1, value="new")

        self.assertEqual(updated["value"], "new")
        self.assertEqual(queue.extract_min()["id"], "a")

    def test_delete(self):
        queue = PersistentPriorityQueue(self.storage_path)
        queue.insert("a", 10, "keep")
        queue.insert("b", 1, "delete")

        deleted = queue.delete("b")

        self.assertEqual(deleted["id"], "b")
        self.assertEqual(queue.extract_min()["id"], "a")
        self.assertTrue(queue.is_empty())

    def test_persistence_across_instances(self):
        first_queue = PersistentPriorityQueue(self.storage_path)
        first_queue.insert("a", 3, {"kind": "persisted"})
        first_queue.insert("b", 2, {"kind": "also persisted"})

        second_queue = PersistentPriorityQueue(self.storage_path)

        self.assertEqual(len(second_queue), 2)
        self.assertEqual(second_queue.extract_min()["id"], "b")
        self.assertEqual(second_queue.extract_max()["id"], "a")


if __name__ == "__main__":
    unittest.main()

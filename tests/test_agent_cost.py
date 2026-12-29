import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import agent_cost

NOW = datetime.now(timezone.utc)


def line(id, output, when=NOW, model="glm-5.4", **usage):
    return json.dumps({
        "timestamp": when.isoformat().replace("+00:00", "Z"),
        "message": {"id": id, "model": model, "usage": {"output_tokens": output, **usage}},
    })


class ReadUsage(unittest.TestCase):
    def read(self, *lines):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder, "project")
            project.mkdir()
            Path(project, "session.jsonl").write_text("\n".join(lines), encoding="utf-8")
            return agent_cost.read_usage(Path(folder), NOW - timedelta(days=7))

    def test_counts_a_response_once_when_it_spans_several_lines(self):
        usage = {"input_tokens": 10, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 100}
        self.assertEqual(self.read(line("a", 1, **usage), line("a", 7, **usage)), ((15, 100, 7), 1))

    def test_skips_old_synthetic_and_broken_lines(self):
        lines = [line("old", 9, when=NOW - timedelta(days=8)), line("s", 9, model="<synthetic>"), '{"usage" broken', line("b", 3)]
        self.assertEqual(self.read(*lines), ((0, 0, 3), 1))

    def test_reports_nothing_for_an_empty_log(self):
        self.assertEqual(self.read(""), ((0, 0, 0), 0))


if __name__ == "__main__":
    unittest.main()

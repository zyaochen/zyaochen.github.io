import json
import unittest
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parent.parent


class SreSearchIndexTest(unittest.TestCase):
    def test_extract_h2_strips_chapter_prefix_and_skips_boilerplate(self):
        sample = "\n".join(
            [
                "# SRE-02｜地基｜可靠性从写下目标开始",
                "## 核心结论",
                "## 第 1 章 · SLI 口径怎么选",
                "## 第 2 章 · 多窗口燃烧率算术",
                "## 反模式与边界",
                "## 参考文献",
            ]
        )
        self.assertEqual(
            build.extract_h2(sample),
            ["SLI 口径怎么选", "多窗口燃烧率算术"],
        )

    def test_committed_search_index_is_valid_and_populated(self):
        idx_path = ROOT / "assets" / "sre-search-index.json"
        self.assertTrue(idx_path.is_file(), "assets/sre-search-index.json missing")
        data = json.loads(idx_path.read_text(encoding="utf-8"))
        self.assertGreater(len(data), 400)
        kinds = {item["k"] for item in data}
        self.assertTrue({"c", "p", "s"}.issubset(kinds))
        for item in data:
            for key in ("k", "g", "r", "b", "id", "t", "u", "h"):
                self.assertIn(key, item)
            self.assertTrue(item["u"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()

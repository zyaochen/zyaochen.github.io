import json
import unittest
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parent.parent


class SreSearchIndexTest(unittest.TestCase):
    def test_extract_h2_strips_chapter_prefix_and_skips_boilerplate(self):
        sample = (
            "# SRE-02｜地基｜可靠性从写下目标开始\n"
            "## 核心结论\n"
            "## 第 1 章 · SLI 口径怎么选\n"
            "## 第 2 章 · 多窗口燃烧率算术\n"
            "## 反模式与边界\n"
            "## 参考文献\n"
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


class LlmSearchIndexTest(unittest.TestCase):
    def test_committed_llm_search_index_covers_all_8_repos(self):
        idx_path = ROOT / "assets" / "llm-search-index.json"
        self.assertTrue(idx_path.is_file(), "assets/llm-search-index.json missing")
        data = json.loads(idx_path.read_text(encoding="utf-8"))
        self.assertGreater(len(data), 250)
        repos = {item["r"] for item in data}
        expected_repos = {s["repo"] for s in build.SERIES}
        self.assertEqual(repos, expected_repos)
        for item in data:
            for key in ("k", "g", "r", "b", "id", "t", "u", "h"):
                self.assertIn(key, item)
            self.assertTrue(item["u"].startswith("https://"))
            if "c" in item:
                self.assertTrue(item["c"].startswith("https://colab.research.google.com/"))


class LangSearchIndexTest(unittest.TestCase):
    def test_committed_lang_search_index_covers_all_9_repos(self):
        idx_path = ROOT / "assets" / "lang-search-index.json"
        self.assertTrue(idx_path.is_file(), "assets/lang-search-index.json missing")
        data = json.loads(idx_path.read_text(encoding="utf-8"))
        self.assertGreater(len(data), 200)
        repos = {item["r"] for item in data}
        expected_repos = {s["repo"] for s in build.LANG_BOOKS} | {build.NGINX["repo"]}
        self.assertEqual(repos, expected_repos)
        nginx_urls = [item["u"] for item in data if item["r"] == build.NGINX["repo"]]
        self.assertGreater(len(nginx_urls), 25)
        for item in data:
            for key in ("k", "g", "r", "b", "id", "t", "u", "h"):
                self.assertIn(key, item)
            self.assertTrue(item["u"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()

"""Offline tests for check_links.py (no network)."""

import tempfile
import unittest
from pathlib import Path

import check_links  # unittest discover -s tools puts tools/ on sys.path


class Target(unittest.TestCase):
    def test_colab_maps_to_raw_notebook(self):
        url = "https://colab.research.google.com/github/zyaochen/zero-to-vllm/blob/main/colab/02-ledger.ipynb"
        self.assertEqual(
            check_links.target(url),
            "https://raw.githubusercontent.com/zyaochen/zero-to-vllm/main/colab/02-ledger.ipynb",
        )

    def test_github_blob_maps_to_raw(self):
        url = "https://github.com/zyaochen/zero-to-llm/blob/main/tools/verify.py"
        self.assertEqual(
            check_links.target(url),
            "https://raw.githubusercontent.com/zyaochen/zero-to-llm/main/tools/verify.py",
        )

    def test_site_drops_fragment(self):
        self.assertEqual(
            check_links.target("https://zyaochen.github.io/#read"), "https://zyaochen.github.io/"
        )

    def test_other_hosts_are_skipped(self):
        self.assertIsNone(check_links.target("https://img.shields.io/badge/x-y-blue"))
        self.assertIsNone(check_links.target("https://www.npmjs.com/package/weft-canvas"))


class Links(unittest.TestCase):
    def test_html_and_markdown_links_and_ids(self):
        with tempfile.TemporaryDirectory() as d:
            page = Path(d) / "p.html"
            page.write_text(
                '<section id="a"><a href="#a">x</a><img src="x.svg" />'
                '<a href="https://example.com/?a=1&amp;b=2">y</a></section>\n'
                "[z](https://zyaochen.github.io/weft/)\n",
                encoding="utf-8",
            )
            found, ids = check_links.links(page)
        self.assertEqual(
            found,
            ["#a", "x.svg", "https://example.com/?a=1&b=2", "https://zyaochen.github.io/weft/"],
        )
        self.assertEqual(ids, {"a"})


if __name__ == "__main__":
    unittest.main()

"""Regression tests for explicit, single-article DEV.to publishing."""

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "publish_devto.py"
spec = importlib.util.spec_from_file_location("publish_devto", MODULE_PATH)
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


class DevtoPublishSelectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_cwd = Path.cwd()
        os.chdir(self.tmp.name)
        Path("articles-en").mkdir()

    def tearDown(self):
        os.chdir(self.old_cwd)
        self.tmp.cleanup()

    def article(self, name, article_id=None):
        front = [
            "---",
            f'title: "{name}"',
            "published: true",
            "tags: [opensource]",
        ]
        if article_id is not None:
            front.append(f"devto_id: {article_id}")
        front.extend(["---", "", f"Body of {name}.", ""])
        path = Path("articles-en") / name
        path.write_text("\n".join(front), encoding="utf-8")
        return path

    def test_no_arguments_never_posts_all_articles(self):
        self.article("one.md", 11)
        self.article("two.md", 22)
        with patch.object(sys, "argv", ["publish_devto.py"]), \
             patch.object(publisher, "request_devto") as send:
            self.assertEqual(publisher.main(), 2)
            send.assert_not_called()

    def test_selected_article_does_not_touch_others(self):
        self.article("one.md", 11)
        other = self.article("two.md", 22)
        initial_other = other.read_bytes()
        with patch.object(sys, "argv", ["publish_devto.py", "articles-en/one.md"]), \
             patch.dict(os.environ, {"DEVTO_API_KEY": "test-token"}), \
             patch.object(publisher, "request_devto", return_value={"id": 11}) as send:
            self.assertEqual(publisher.main(), 0)
            self.assertEqual(send.call_count, 1)
            self.assertEqual(send.call_args.args[:3], (
                "test-token", "PUT", "https://dev.to/api/articles/11"
            ))
        self.assertEqual(other.read_bytes(), initial_other)

    def test_new_article_records_remote_id(self):
        path = self.article("new.md")
        with patch.object(sys, "argv", ["publish_devto.py", "articles-en/new.md"]), \
             patch.dict(os.environ, {"DEVTO_API_KEY": "test-token"}), \
             patch.object(publisher, "request_devto", return_value={"id": 101}) as send:
            self.assertEqual(publisher.main(), 0)
            self.assertEqual(send.call_count, 1)
            self.assertEqual(send.call_args.args[1], "POST")
        self.assertIn("devto_id: 101", path.read_text(encoding="utf-8"))

    def test_duplicate_path_publishes_once(self):
        self.article("same.md", 42)
        with patch.object(sys, "argv", [
            "publish_devto.py", "articles-en/same.md", "articles-en/same.md"
        ]), patch.dict(os.environ, {"DEVTO_API_KEY": "test-token"}), \
             patch.object(publisher, "request_devto", return_value={"id": 42}) as send:
            self.assertEqual(publisher.main(), 0)
            send.assert_called_once()

    def test_all_paths_validated_before_first_api_call(self):
        self.article("valid.md", 77)
        with patch.object(sys, "argv", [
            "publish_devto.py", "articles-en/valid.md", "articles-en/missing.md"
        ]), patch.dict(os.environ, {"DEVTO_API_KEY": "test-token"}), \
             patch.object(publisher, "request_devto") as send:
            with self.assertRaises(FileNotFoundError):
                publisher.main()
            send.assert_not_called()

    def test_rejects_paths_outside_flat_articles_directory(self):
        self.article("valid.md", 42)
        with patch.object(sys, "argv", [
            "publish_devto.py", "articles-en/../articles-en/valid.md"
        ]), patch.object(publisher, "request_devto") as send:
            with self.assertRaises(ValueError):
                publisher.main()
            send.assert_not_called()

    def test_missing_api_key_is_an_error_not_a_silent_success(self):
        self.article("valid.md", 42)
        with patch.object(sys, "argv", ["publish_devto.py", "articles-en/valid.md"]), \
             patch.dict(os.environ, {}, clear=True), \
             patch.object(publisher, "request_devto") as send:
            self.assertEqual(publisher.main(), 2)
            send.assert_not_called()


if __name__ == "__main__":
    unittest.main()

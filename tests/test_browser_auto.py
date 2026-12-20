import importlib.util
import unittest

from tests.helpers import ROOT, run

SCRIPT = ROOT / "scripts" / "browser_auto.py"


def load_module():
    spec = importlib.util.spec_from_file_location("browser_auto", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ParseActionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module()

    def test_fill(self):
        self.assertEqual(self.mod.parse_action("fill:#user=admin"),
                         ("fill", "#user", "admin"))

    def test_fill_keeps_equals_in_value(self):
        self.assertEqual(self.mod.parse_action("fill:#q=a=b"),
                         ("fill", "#q", "a=b"))

    def test_click(self):
        self.assertEqual(self.mod.parse_action("click:#go"),
                         ("click", "#go", None))

    def test_upload(self):
        self.assertEqual(self.mod.parse_action("upload:#f=./x.pdf"),
                         ("upload", "#f", "./x.pdf"))

    def test_press(self):
        self.assertEqual(self.mod.parse_action("press:#q=Enter"),
                         ("press", "#q", "Enter"))

    def test_wait_milliseconds(self):
        self.assertEqual(self.mod.parse_action("wait:500"),
                         ("wait", None, 500))

    def test_waitfor_selector(self):
        self.assertEqual(self.mod.parse_action("waitfor:#done"),
                         ("waitfor", "#done", None))

    def test_rejects_unknown_action(self):
        with self.assertRaises(ValueError):
            self.mod.parse_action("explode:#x")

    def test_rejects_malformed(self):
        for spec in ("fill", "fill:#user", "wait:abc", "click:"):
            with self.assertRaises(ValueError, msg=spec):
                self.mod.parse_action(spec)


class CliTests(unittest.TestCase):
    def test_help(self):
        r = run(SCRIPT, "--help")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_missing_playwright_hint(self):
        try:
            import playwright.sync_api  # noqa: F401
        except ImportError:
            pass
        else:
            self.skipTest("playwright installed")
        r = run(SCRIPT, "https://example.com")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("pip install playwright", r.stderr)


if __name__ == "__main__":
    unittest.main()

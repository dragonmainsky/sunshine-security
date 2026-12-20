#!/usr/bin/env python3
"""browser_auto.py - optional Playwright helper for JS-heavy web challenges.

Use it when curl cannot follow the application: JS-rendered pages, SPA login
flows, client-side validation, or uploads wired by JavaScript.

Install (optional dependency, not required by the skill):
    pip install playwright
    python -m playwright install chromium

Example:
    python scripts/browser_auto.py https://target/ --headed \\
        --do "fill:#user=admin" --do "click:#login" \\
        --do "waitfor:#dashboard" --screenshot out.png --html out.html \\
        --log-requests

Keep the target in scope, do not abuse rate limits, and never auto-submit
flags: this helper only drives the browser, submission stays manual.
"""
import argparse
import json
import sys
from pathlib import Path

ACTIONS = ("fill", "click", "upload", "press", "wait", "waitfor")


def parse_action(spec):
    """Parse one --do string into (kind, selector, value)."""
    kind, sep, rest = spec.partition(":")
    kind = kind.strip()
    if not sep or kind not in ACTIONS:
        raise ValueError("unknown action %r (use one of: %s)"
                         % (spec, ", ".join(ACTIONS)))
    if kind in ("fill", "upload", "press"):
        selector, sep2, value = rest.partition("=")
        if not sep2 or not selector.strip() or not value.strip():
            raise ValueError("%s needs <selector>=<value>: %r" % (kind, spec))
        return (kind, selector.strip(), value)
    if kind in ("click", "waitfor"):
        if not rest.strip():
            raise ValueError("%s needs a selector: %r" % (kind, spec))
        return (kind, rest.strip(), None)
    try:
        ms = int(rest.strip())
    except ValueError:
        raise ValueError("wait needs milliseconds: %r" % spec)
    if ms < 0:
        raise ValueError("wait needs a non-negative value: %r" % spec)
    return ("wait", None, ms)


def load_playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[!] playwright is not installed. Install with:", file=sys.stderr)
        print("    pip install playwright", file=sys.stderr)
        print("    python -m playwright install chromium", file=sys.stderr)
        raise SystemExit(3)
    return sync_playwright


def run_browser(sync_playwright, a, actions):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not a.headed)
        try:
            context = browser.new_context(
                ignore_https_errors=a.ignore_https_errors,
                user_agent=a.user_agent or None)
            if a.cookie_file:
                cookies = json.loads(
                    Path(a.cookie_file).read_text(encoding="utf-8"))
                context.add_cookies(cookies)
            page = context.new_page()
            page.set_default_timeout(a.timeout)
            if a.log_requests:
                page.on("request",
                        lambda r: print("[req] %s %s" % (r.method, r.url)))
                page.on("response",
                        lambda r: print("[res] %s %s" % (r.status, r.url)))
            resp = page.goto(a.url, wait_until="domcontentloaded")
            status = resp.status if resp else "-"
            print("[ok] status=%s url=%s title=%r"
                  % (status, page.url, page.title()))
            for kind, sel, val in actions:
                if kind == "fill":
                    page.fill(sel, val)
                elif kind == "click":
                    page.click(sel)
                elif kind == "upload":
                    page.set_input_files(sel, val)
                elif kind == "press":
                    page.press(sel, val)
                elif kind == "wait":
                    page.wait_for_timeout(val)
                elif kind == "waitfor":
                    page.wait_for_selector(sel)
                print("[ok] %s %s" % (kind, sel if sel is not None else val))
            if a.screenshot:
                page.screenshot(path=a.screenshot, full_page=True)
                print("[ok] screenshot: %s" % a.screenshot)
            if a.html:
                Path(a.html).write_text(page.content(), encoding="utf-8")
                print("[ok] html: %s" % a.html)
            if a.save_cookies:
                Path(a.save_cookies).write_text(
                    json.dumps(context.cookies(), indent=2), encoding="utf-8")
                print("[ok] cookies: %s" % a.save_cookies)
        finally:
            browser.close()


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Optional Playwright helper for JS-heavy web challenges.",
        epilog="Example: browser_auto.py https://target/ "
               "--do 'fill:#user=admin' --do 'click:#login' "
               "--screenshot out.png")
    ap.add_argument("url", help="target URL (in scope only)")
    ap.add_argument("--do", action="append", default=[], metavar="ACTION",
                    help="action, repeatable in order: fill:<sel>=<value>, "
                         "click:<sel>, upload:<sel>=<path>, "
                         "press:<sel>=<key>, wait:<ms>, waitfor:<sel>")
    ap.add_argument("--headed", action="store_true",
                    help="show the browser window")
    ap.add_argument("--timeout", type=int, default=30000,
                    help="default timeout in ms (default: 30000)")
    ap.add_argument("--ignore-https-errors", action="store_true",
                    help="accept self-signed certificates")
    ap.add_argument("--user-agent", help="override the user agent")
    ap.add_argument("--cookie-file",
                    help="JSON cookie list to load before navigating")
    ap.add_argument("--save-cookies",
                    help="write the final cookies as JSON to this path")
    ap.add_argument("--screenshot",
                    help="save a full-page PNG screenshot here")
    ap.add_argument("--html",
                    help="save the final page HTML here")
    ap.add_argument("--log-requests", action="store_true",
                    help="print every request and response")
    a = ap.parse_args(argv)

    try:
        actions = [parse_action(s) for s in a.do]
    except ValueError as exc:
        print("[!] %s" % exc, file=sys.stderr)
        return 2

    sync_playwright = load_playwright()
    try:
        run_browser(sync_playwright, a, actions)
    except Exception as exc:  # playwright raises its own error types
        print("[!] browser action failed: %s" % exc, file=sys.stderr)
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

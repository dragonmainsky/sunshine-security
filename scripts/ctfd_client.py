#!/usr/bin/env python3
"""Opt-in CTFd API client. Token auth only; no password login."""
import json
import os
import stat
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

try:
    from ctf_library import home_dir
except ImportError:  # imported as scripts.ctfd_client in tests
    from scripts.ctf_library import home_dir


class CTFdError(Exception):
    pass


def _same_origin(a: str, b: str) -> bool:
    pa = urllib.parse.urlparse(a)
    pb = urllib.parse.urlparse(b)
    return (pa.scheme.lower(), pa.netloc.lower()) == (
        pb.scheme.lower(), pb.netloc.lower())


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and not _same_origin(new.full_url, req.full_url):
            new.headers.pop("Authorization", None)
            new.unredirected_hdrs.pop("Authorization", None)
        return new


_OPENER = urllib.request.build_opener(_SafeRedirect)


def config_path() -> Path:
    return home_dir() / "config.json"


def save_config(url: str, token: str, path: Path | None = None) -> Path:
    url = (url or "").strip().rstrip("/")
    token = (token or "").strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        raise ValueError("URL must start with http:// or https://")
    if not token:
        raise ValueError("token must not be empty")
    p = Path(path).expanduser().resolve() if path else config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"url": url, "token": token}, indent=2),
                 encoding="utf-8")
    try:
        os.chmod(p, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    return p


def load_config(path: Path | None = None) -> dict:
    p = Path(path).expanduser().resolve() if path else config_path()
    if not p.exists():
        raise FileNotFoundError(str(p))
    data = json.loads(p.read_text(encoding="utf-8"))
    if not data.get("url") or not data.get("token"):
        raise ValueError("config is missing url or token")
    return data


def api(cfg: dict, endpoint: str, method: str = "GET",
        data: dict | None = None) -> dict:
    url = cfg["url"].rstrip("/") + endpoint
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", "Token %s" % cfg["token"])
    req.add_header("Accept", "application/json")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with _OPENER.open(req, timeout=30) as resp:
            payload = resp.read()
    except urllib.error.HTTPError as e:
        raise CTFdError("CTFd HTTP %s for %s" % (e.code, endpoint))
    except urllib.error.URLError as e:
        raise CTFdError("CTFd connection failed: %s" % e.reason)
    try:
        parsed = json.loads(payload.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        raise CTFdError("CTFd returned non-JSON for %s" % endpoint)
    if isinstance(parsed, dict) and parsed.get("success") is False:
        raise CTFdError("CTFd rejected the request: %s" % endpoint)
    return parsed


def list_challenges(cfg: dict) -> list[dict]:
    parsed = api(cfg, "/api/v1/challenges")
    data = parsed.get("data", []) if isinstance(parsed, dict) else []
    return data if isinstance(data, list) else []


def download_challenge_files(cfg: dict, challenge_id: int,
                             dest: Path) -> list[Path]:
    parsed = api(cfg, "/api/v1/challenges/%s" % challenge_id)
    detail = parsed.get("data", {}) if isinstance(parsed, dict) else {}
    files = detail.get("files", []) if isinstance(detail, dict) else []
    dest = Path(dest).expanduser().resolve()
    dest.mkdir(parents=True, exist_ok=True)
    saved = []
    for item in files:
        raw_url = item.get("url") or ""
        if not raw_url:
            continue
        url = urllib.parse.urljoin(cfg["url"].rstrip("/") + "/", raw_url)
        name = Path(item.get("name") or urllib.parse.urlparse(url).path).name
        if name in ("", ".", ".."):
            continue
        req = urllib.request.Request(url)
        if _same_origin(url, cfg["url"]):
            req.add_header("Authorization", "Token %s" % cfg["token"])
        try:
            with _OPENER.open(req, timeout=30) as resp:
                blob = resp.read()
        except (urllib.error.HTTPError, urllib.error.URLError) as e:
            raise CTFdError("download failed for %s: %s" % (name, e))
        target = dest / name
        target.write_bytes(blob)
        saved.append(target)
    return saved


def submit_flag(cfg: dict, challenge_id: int, flag: str) -> dict:
    parsed = api(cfg, "/api/v1/challenges/attempt", method="POST",
                 data={"challenge_id": int(challenge_id), "submission": flag})
    return parsed.get("data", {}) if isinstance(parsed, dict) else {}

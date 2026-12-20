import io
import json
import struct
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

from tests.helpers import ROOT, run

SCRIPT = ROOT / "scripts" / "stego_carve.py"


def chunk(kind: bytes, data: bytes) -> bytes:
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def minimal_png() -> bytes:
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(b"\x00\x00\x00\x00"))
            + chunk(b"IEND", b""))


def zip_bytes(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
    return buf.getvalue()


class StegoCarveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_scan_and_carve_png_trailer(self):
        zdata = zip_bytes({"exfil_report.txt": b"FLAG{trailer}"})
        image = self.base / "badge.png"
        image.write_bytes(minimal_png() + zdata)

        r = run(SCRIPT, "scan", str(image), "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = json.loads(r.stdout)
        self.assertEqual(info["format"], "png")
        self.assertEqual(info["trailer_size"], len(zdata))
        self.assertTrue(info["magic"].startswith("zip"), info)

        out = self.base / "carved.zip"
        r = run(SCRIPT, "carve", str(image), str(out))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with zipfile.ZipFile(out) as z:
            self.assertIn("exfil_report.txt", z.namelist())
            self.assertEqual(z.read("exfil_report.txt"), b"FLAG{trailer}")

    def test_scan_jpeg_trailer(self):
        # SOI + APP0 length-2 segment + EOI, then an appended ZIP.
        jpeg = b"\xff\xd8\xff\xe0\x00\x04AB\xff\xd9"
        zdata = zip_bytes({"note.txt": b"hello"})
        image = self.base / "photo.jpg"
        image.write_bytes(jpeg + zdata)
        r = run(SCRIPT, "scan", str(image), "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = json.loads(r.stdout)
        self.assertEqual(info["format"], "jpeg")
        self.assertEqual(info["trailer_size"], len(zdata))

    def test_scan_clean_png_reports_no_trailer(self):
        image = self.base / "clean.png"
        image.write_bytes(minimal_png())
        r = run(SCRIPT, "scan", str(image), "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = json.loads(r.stdout)
        self.assertEqual(info["trailer_size"], 0)
        self.assertEqual(info["magic"], "none")

    def test_repair_zeroed_zip_header(self):
        original = self.base / "secret.zip"
        original.write_bytes(zip_bytes({"flag.txt": b"FLAG{repaired}"}))
        data = bytearray(original.read_bytes())
        data[0:4] = b"\x00\x00\x00\x00"
        broken = self.base / "broken.zip"
        broken.write_bytes(data)
        fixed = self.base / "fixed.zip"
        r = run(SCRIPT, "repair", str(broken), str(fixed))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with zipfile.ZipFile(fixed) as z:
            self.assertEqual(z.read("flag.txt"), b"FLAG{repaired}")

    def test_list_filters_by_size_and_name(self):
        archive = self.base / "nested.zip"
        archive.write_bytes(zip_bytes({
            "tiny.txt": b"x",
            "large.txt": b"A" * 200,
            "other.bin": b"B" * 100,
        }))
        r = run(SCRIPT, "list", str(archive), "--min-size", "50", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        names = [e["name"] for e in json.loads(r.stdout)]
        self.assertEqual(sorted(names), ["large.txt", "other.bin"])

        r = run(SCRIPT, "list", str(archive), "--grep", "large", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([e["name"] for e in json.loads(r.stdout)],
                         ["large.txt"])

    def test_extract_filters_content_and_blocks_traversal(self):
        archive = self.base / "nested.zip"
        archive.write_bytes(zip_bytes({
            "real.txt": b"FLAG{inside}",
            "decoy.txt": b"nothing",
            "../escape.txt": b"FLAG{escape}",
        }))
        out = self.base / "out"
        r = run(SCRIPT, "extract", str(archive), str(out),
                "--content-regex", r"FLAG\{")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((out / "real.txt").exists())
        self.assertFalse((out / "decoy.txt").exists())
        self.assertFalse((self.base / "escape.txt").exists())
        self.assertFalse((out / "escape.txt").exists())

    def test_extract_blocks_windows_drive_relative(self):
        archive = self.base / "nested.zip"
        archive.write_bytes(zip_bytes({
            "ok.txt": b"FLAG{ok}",
            "C:evil.txt": b"FLAG{drive}",
        }))
        out = self.base / "out"
        r = run(SCRIPT, "extract", str(archive), str(out), cwd=self.base)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((out / "ok.txt").exists())
        self.assertFalse((self.base / "evil.txt").exists())
        self.assertFalse((out / "C:evil.txt").exists())

    def test_extract_respects_max_size(self):
        archive = self.base / "nested.zip"
        archive.write_bytes(zip_bytes({
            "small.txt": b"FLAG{small}",
            "big.txt": b"FLAG{big}" + b"A" * 100000,
        }))
        out = self.base / "out"
        r = run(SCRIPT, "extract", str(archive), str(out), "--max-size", "1000")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((out / "small.txt").exists())
        self.assertFalse((out / "big.txt").exists())


if __name__ == "__main__":
    unittest.main()

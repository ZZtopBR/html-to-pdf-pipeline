"""End-to-end tests: real Chromium, real PDFs.

Run: python -m unittest discover -s tests -v
"""

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import html_to_pdf as h  # noqa: E402
from pypdf import PdfReader  # noqa: E402

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page {{ margin: 0; }} body {{ padding: 14mm; font-family: sans-serif; }}
.section {{ page-break-before: always; }}
</style></head><body><h1>{title}</h1><p>First page</p>
<div class="section"><h2>Second page</h2></div></body></html>"""


class HtmlToPdfTest(unittest.TestCase):
    def setUp(self):
        # A folder with a space and an accent: paths like these broke the old file:/// URL.
        self.tmp = Path(tempfile.mkdtemp(prefix="h2p_")) / "my files ção"
        self.tmp.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp.parent, ignore_errors=True)

    def write(self, name, title="Hello"):
        path = self.tmp / name
        path.write_text(PAGE.format(title=title), encoding="utf-8")
        return path

    def test_single_file_next_to_source(self):
        src = self.write("report.html")
        out = h.html_to_pdf(str(src), wait_ms=200)
        self.assertEqual(Path(out), src.with_suffix(".pdf"))
        reader = PdfReader(out)
        self.assertEqual(len(reader.pages), 2, "the CSS page break must give 2 pages")
        self.assertIn("Hello", reader.pages[0].extract_text())

    def test_relative_path(self):
        src = self.write("rel.html")
        cwd = os.getcwd()
        os.chdir(self.tmp)
        try:
            out = h.html_to_pdf("rel.html", wait_ms=200)
        finally:
            os.chdir(cwd)
        self.assertTrue((self.tmp / Path(out).name).is_file())

    def test_safe_mode(self):
        src = self.write("safe.html", title="Safe")
        out = h.html_to_pdf(str(src), str(self.tmp / "safe_out.pdf"), wait_ms=200, safe_mode=True)
        self.assertIn("Safe", PdfReader(out).pages[0].extract_text())

    def test_batch_with_output_option(self):
        self.write("a.html", "A")
        self.write("b.html", "B")
        out_dir = self.tmp / "pdfs"
        code = h.main([str(self.tmp), "--batch", "--output", str(out_dir), "--wait", "200"])
        self.assertEqual(code, 0)
        self.assertEqual(sorted(p.name for p in out_dir.glob("*.pdf")), ["a.pdf", "b.pdf"])

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            h.html_to_pdf(str(self.tmp / "nope.html"))
        self.assertEqual(h.main([str(self.tmp / "nope.html")]), 1)


if __name__ == "__main__":
    unittest.main()
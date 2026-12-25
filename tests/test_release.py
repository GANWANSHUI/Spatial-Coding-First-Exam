"""The released tree should support an offline score check without the data ZIP."""
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
import unittest

from tools.verify_results import REFERENCE, verify

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_local_documentation_links(self):
        # Only check the release guides, independent of local experiment notes.
        pages = ("README.md", "CHANGELOG.md", "docs/Tutorial.md", "docs/Reproduction.md", "docs/Datasets.md")
        for name in pages:
            page = ROOT / name
            for link in re.findall(r'(?:\]\(|(?:href|src)=")([^")]+)', page.read_text()):
                if link.startswith(("http:", "https:")):
                    continue
                path, _, fragment = link.partition("#")
                target = page.parent / path if path else page
                self.assertTrue(target.exists(), (page.name, link))
                if fragment and target.suffix == ".md":
                    # The guides use plain, unique Markdown headings.
                    body = re.sub(r"^```.*?^```", "", target.read_text(), flags=re.M | re.S)
                    titles = re.findall(r"^#{1,6} +(.+)$", body, re.M)
                    anchors = {re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-") for t in titles}
                    self.assertIn(fragment, anchors, (page.name, link))

    def test_readme_bibtex_matches_download(self):
        readme = (ROOT / "README.md").read_text()
        entries = re.findall(r"```bibtex\n(.*?)\n```", readme, re.S)
        self.assertEqual(entries, [(ROOT / "citation.bib").read_text().strip()])

    def test_reference_comparison_rejects_changed_metric(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "fresh"
            shutil.copytree(REFERENCE, folder)
            self.assertEqual(round(verify(folder), 2), 79.51)
            summary = folder / "summary-single_rgb.json"
            data = json.loads(summary.read_text())
            data["overall"]["point_m"] = 0
            summary.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "point_m"):
                verify(folder)

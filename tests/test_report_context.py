"""The shipped Rossi smoke test must describe technical sensitivities truthfully in its deck."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class ExecutiveReportContext(unittest.TestCase):
    def test_rossi_scenario_types_and_executive_cards(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "src/survival_strategy_framework.py"),
                 "--demo", "rossi", "--output-root", str(output)],
                env=dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MPLBACKEND="Agg"),
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            deck, = output.rglob("Survival_Strategy_Deck.pptx")
            with ZipFile(deck) as archive:
                def slide_words(number):
                    slide = ElementTree.fromstring(archive.read(f"ppt/slides/slide{number}.xml"))
                    return [node.text for node in slide.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}t")]
                intro = " ".join(slide_words(1))
                curve = " ".join(slide_words(4))
                executive = slide_words(8)
            self.assertIn("3 configured scenarios (control, technical)", intro)
            self.assertNotIn("stress scenarios", curve)
            self.assertIn("Source: Rossi public recidivism follow-up (lifelines).", executive)
            self.assertEqual(executive[executive.index("Configured scenarios") - 1], "3")
            self.assertEqual(executive[executive.index("Improvement scenarios") - 1], "0")
            self.assertNotIn("Best modeled hazard reduction", executive)


if __name__ == "__main__":
    unittest.main()

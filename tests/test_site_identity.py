"""The site presents itself as Banzai Chess and only serves artwork it may redistribute."""

import re
import unittest
from pathlib import Path

import test_logger
from site_config import is_disabled_path

test_logger.init_test_logger()

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"


class SiteIdentityTestCase(unittest.TestCase):
    def test_features_page_of_pychess_is_closed(self):
        self.assertTrue(is_disabled_path("/features"))

    def test_chess_guides_use_local_pictures_and_links(self):
        guides = [*STATIC.glob("docs/**/chess.md"), *STATIC.glob("docs/**/chess960.md")]
        self.assertGreaterEqual(len(guides), 10)
        for guide in guides:
            text = guide.read_text(encoding="utf-8")
            with self.subTest(guide=guide.relative_to(ROOT)):
                self.assertNotRegex(text.lower(), "pychess")
                for path in re.findall(r"!\[[^]]*\]\(([^)]*)\)", text):
                    self.assertTrue((ROOT / path.lstrip("/")).is_file(), path)

    def test_no_artwork_with_unsuitable_licence(self):
        for name in ("alpha", "alfaerie", "shogi/Greenwade", "chushogi/greenwade", "ataxx/cat-dog"):
            self.assertFalse((STATIC / "images/pieces" / name).exists(), name)
        for name in (
            "AngryBirds.png",
            "Darth-Vader-Comic.jpg",
            "one-flew-over-the-cuckoos-nest.jpg",
            "spartan-kick.jpg",
            "puzzles.jpg",
            "zen.png",
            "four-countries.jpg",
            "variant-authors/reinhard-scharnagl.jpg",
            "variant-authors/tim-paulden.jpg",
        ):
            self.assertFalse((STATIC / "images" / name).exists(), name)


if __name__ == "__main__":
    unittest.main(verbosity=2)

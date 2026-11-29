"""The stock server review and the runtime start identity name the same stock files."""
import unittest

from omp_strata.profile import start_path_sources
from scripts.upstream_watch import SERVER_REVIEWS


class StartPathReviewTests(unittest.TestCase):
    def test_reviewed_server_files_are_the_engine_start_identity(self):
        # A file reviewed but not hashed into the runtime identity (or the reverse) could change unnoticed on a host.
        reviews = {key: review for key, review in SERVER_REVIEWS.items() if review.get("files")}
        self.assertIn("0.2.23", reviews)
        for key, review in reviews.items():
            with self.subTest(release=key, engine=review["engine"]):
                identity = {path.removeprefix("terminal/") for path in start_path_sources(review["engine"])}
                self.assertEqual(set(review["files"]), identity)


if __name__ == "__main__":
    unittest.main()

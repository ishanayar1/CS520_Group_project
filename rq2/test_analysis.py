
import unittest
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"


class TestRQ2Analysis(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.refs = pd.read_csv(
            RESULTS_DIR / "classified_refs.csv"
        )
        cls.summary = pd.read_csv(
            RESULTS_DIR / "summary_statistics.csv"
        )

    def test_task_status_values(self):
        self.assertTrue(
            self.refs["task_done"].isin([0, 1]).all()
        )

    def test_path_status_values(self):
        self.assertTrue(
            self.refs["path_status"]
            .isin(["exists", "missing", "unknown"])
            .all()
        )

    def test_classification_matches_existence(self):
        expected = self.refs["exists_at_anchor"].map({
            1.0: "exists",
            0.0: "missing"
        }).fillna("unknown")

        self.assertTrue(
            (self.refs["path_status"] == expected).all()
        )

    def test_reference_counts(self):
        for _, row in self.summary.iterrows():
            total = (
                row["existing_paths"]
                + row["missing_paths"]
                + row["unknown_paths"]
            )

            self.assertEqual(
                row["total_references"], total
            )

    def test_known_reference_counts(self):
        for _, row in self.summary.iterrows():
            known = (
                row["existing_paths"]
                + row["missing_paths"]
            )

            self.assertEqual(
                row["known_references"], known
            )

    def test_existence_rates(self):
        for _, row in self.summary.iterrows():
            expected_rate = (
                row["existing_paths"]
                / row["known_references"] * 100
            )

            self.assertAlmostEqual(
                row["existence_rate_pct"],
                expected_rate,
                places=5
            )

    def test_summary_matches_reference_data(self):
        for _, row in self.summary.iterrows():
            subset = self.refs[
                self.refs["task_done"] == row["task_done"]
            ]

            self.assertEqual(
                len(subset), row["total_references"]
            )

            self.assertEqual(
                (subset["path_status"] == "exists").sum(),
                row["existing_paths"]
            )

            self.assertEqual(
                (subset["path_status"] == "missing").sum(),
                row["missing_paths"]
            )

            self.assertEqual(
                (subset["path_status"] == "unknown").sum(),
                row["unknown_paths"]
            )


if __name__ == "__main__":
    unittest.main()

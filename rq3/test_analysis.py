import unittest

import pandas as pd

from analyze_tool_cochange import classify_tool_prs, wilson_interval


class TestRQ3Analysis(unittest.TestCase):
    def test_rates_are_calculated_per_tool_and_multi_tool_prs_are_counted(self):
        prs = pd.DataFrame(
            [
                {
                    "tool": "openspec",
                    "repo_name": "example/repo",
                    "pr_number": 1,
                    "n_spec_files": 1,
                    "touches_code": 1,
                },
                {
                    "tool": "openspec",
                    "repo_name": "example/repo",
                    "pr_number": 2,
                    "n_spec_files": 2,
                    "touches_code": 0,
                },
                {
                    "tool": "speckit",
                    "repo_name": "example/repo",
                    "pr_number": 1,
                    "n_spec_files": 1,
                    "touches_code": 0,
                },
            ]
        )

        classified, summary = classify_tool_prs(prs)
        openspec = summary.set_index("tool").loc["openspec"]
        speckit = summary.set_index("tool").loc["speckit"]

        self.assertEqual(len(classified), 3)
        self.assertEqual(openspec["eligible_prs"], 2)
        self.assertEqual(openspec["spec_code_prs"], 1)
        self.assertEqual(openspec["spec_only_prs"], 1)
        self.assertEqual(openspec["co_change_rate_pct"], 50)
        self.assertEqual(openspec["multi_tool_prs"], 1)
        self.assertEqual(speckit["eligible_prs"], 1)
        self.assertEqual(speckit["co_change_rate_pct"], 0)
        self.assertEqual(speckit["multi_tool_prs"], 1)

    def test_duplicate_records_within_a_tool_count_once(self):
        prs = pd.DataFrame(
            [
                {
                    "tool": "openspec",
                    "repo_name": "example/repo",
                    "pr_number": 1,
                    "n_spec_files": 1,
                    "touches_code": 0,
                },
                {
                    "tool": "openspec",
                    "repo_name": "example/repo",
                    "pr_number": 1,
                    "n_spec_files": 1,
                    "touches_code": 1,
                },
            ]
        )

        classified, summary = classify_tool_prs(prs)

        self.assertEqual(len(classified), 1)
        self.assertEqual(classified.iloc[0]["touches_code"], 1)
        self.assertTrue(classified.iloc[0]["classification_conflict"])
        self.assertEqual(summary.iloc[0]["eligible_prs"], 1)
        self.assertEqual(summary.iloc[0]["classification_conflicts"], 1)

    def test_pull_requests_without_spec_changes_are_excluded(self):
        prs = pd.DataFrame(
            [
                {
                    "tool": "openspec",
                    "repo_name": "example/repo",
                    "pr_number": 1,
                    "n_spec_files": 0,
                    "touches_code": 1,
                },
                {
                    "tool": "openspec",
                    "repo_name": "example/repo",
                    "pr_number": 2,
                    "n_spec_files": 1,
                    "touches_code": 0,
                },
            ]
        )

        classified, summary = classify_tool_prs(prs)

        self.assertEqual(len(classified), 1)
        self.assertEqual(summary.iloc[0]["eligible_prs"], 1)
        self.assertEqual(summary.iloc[0]["spec_only_prs"], 1)

    def test_missing_tool_label_is_an_error(self):
        prs = pd.DataFrame(
            [
                {
                    "tool": None,
                    "repo_name": "example/repo",
                    "pr_number": 1,
                    "n_spec_files": 1,
                    "touches_code": 1,
                }
            ]
        )

        with self.assertRaisesRegex(ValueError, "must have tool"):
            classify_tool_prs(prs)

    def test_invalid_cochange_indicator_is_an_error(self):
        prs = pd.DataFrame(
            [
                {
                    "tool": "openspec",
                    "repo_name": "example/repo",
                    "pr_number": 1,
                    "n_spec_files": 1,
                    "touches_code": 2,
                }
            ]
        )

        with self.assertRaisesRegex(ValueError, "only 0 or 1"):
            classify_tool_prs(prs)

    def test_wilson_interval_contains_observed_rate(self):
        lower, upper = wilson_interval(8, 10)

        self.assertLess(lower, 0.8)
        self.assertGreater(upper, 0.8)
        self.assertGreaterEqual(lower, 0)
        self.assertLessEqual(upper, 1)

    def test_wilson_interval_rejects_empty_sample(self):
        with self.assertRaisesRegex(ValueError, "at least one"):
            wilson_interval(0, 0)


if __name__ == "__main__":
    unittest.main()

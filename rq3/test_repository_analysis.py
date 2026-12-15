import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from analyze_tool_cochange import (
    classify_tool_prs as original_classify,
)

from repository_analysis import (
    classify_tool_prs,
    calculate_repository_statistics,
    summarize_tools,
    analyze,
)

from bootstrap_analysis import (
    bootstrap_tool,
    calculate_tool_intervals,
)

from repository_plots import generate_plots


def sample_prs():
    return pd.DataFrame([
        ("openspec", "org/a", 1, 1, 1),
        ("openspec", "org/a", 2, 1, 1),
        ("openspec", "org/a", 3, 2, 1),
        ("openspec", "org/b", 1, 1, 0),
        ("speckit", "org/a", 1, 1, 0),
        ("speckit", "org/c", 1, 1, 1),
        ("speckit", "org/c", 2, 0, 1),
    ], columns=[
        "tool",
        "repo_name",
        "pr_number",
        "n_spec_files",
        "touches_code",
    ])


def sample_repositories(n=50):
    return pd.DataFrame({
        "tool": ["openspec"] * n,
        "repo_name": [
            f"org/repo-{i:03d}" for i in range(n)
        ],
        "total_prs": [10] * n,
        "spec_code_prs": [
            i % 11 for i in range(n)
        ],
    })


class TestClassification(unittest.TestCase):

    def test_excludes_ineligible_prs(self):
        result = classify_tool_prs(sample_prs())
        self.assertEqual(len(result), 6)

    def test_preserves_multi_tool_prs(self):
        result = classify_tool_prs(sample_prs())

        matching = result.loc[
            result["repo_name"].eq("org/a")
            & result["pr_number"].eq(1)
        ]

        self.assertEqual(len(matching), 2)
        self.assertEqual(
            set(matching["touches_code"]), {0, 1}
        )

    def test_duplicate_prs_count_once_per_tool(self):
        prs = sample_prs()

        prs = pd.concat(
            [prs, prs.iloc[[0]]],
            ignore_index=True,
        )

        result = classify_tool_prs(prs)
        self.assertEqual(len(result), 6)

    def test_conflicting_duplicates_use_maximum(self):
        prs = sample_prs()

        duplicate = prs.iloc[[0]].copy()
        duplicate["touches_code"] = 0

        prs = pd.concat(
            [prs, duplicate],
            ignore_index=True,
        )

        result = classify_tool_prs(prs)

        row = result.loc[
            result["tool"].eq("openspec")
            & result["repo_name"].eq("org/a")
            & result["pr_number"].eq(1)
        ]

        self.assertEqual(len(row), 1)
        self.assertEqual(
            row.iloc[0]["touches_code"], 1
        )

    def test_matches_original_classification(self):
        prs = sample_prs()

        original, _ = original_classify(prs)
        current = classify_tool_prs(prs)

        keys = ["tool", "repo_name", "pr_number"]
        columns = keys + ["touches_code"]

        pd.testing.assert_frame_equal(
            original[columns]
            .sort_values(keys)
            .reset_index(drop=True),
            current[columns]
            .sort_values(keys)
            .reset_index(drop=True),
            check_dtype=False,
        )

    def test_missing_required_column(self):
        prs = sample_prs().drop(columns="tool")

        with self.assertRaises(ValueError):
            classify_tool_prs(prs)

    def test_invalid_spec_count(self):
        prs = sample_prs()
        prs.loc[0, "n_spec_files"] = -1

        with self.assertRaises(ValueError):
            classify_tool_prs(prs)

    def test_missing_spec_count(self):
        prs = sample_prs()
        prs.loc[0, "n_spec_files"] = np.nan

        with self.assertRaises(ValueError):
            classify_tool_prs(prs)

    def test_invalid_cochange_indicator(self):
        prs = sample_prs()
        prs.loc[0, "touches_code"] = 2

        with self.assertRaises(ValueError):
            classify_tool_prs(prs)

    def test_missing_repository(self):
        prs = sample_prs()
        prs.loc[0, "repo_name"] = None

        with self.assertRaises(ValueError):
            classify_tool_prs(prs)

    def test_empty_tool_name(self):
        prs = sample_prs()
        prs.loc[0, "tool"] = ""

        with self.assertRaises(ValueError):
            classify_tool_prs(prs)

    def test_no_eligible_prs(self):
        prs = sample_prs()
        prs["n_spec_files"] = 0

        with self.assertRaises(ValueError):
            classify_tool_prs(prs)


class TestRepositoryStatistics(unittest.TestCase):

    def setUp(self):
        self.classified = classify_tool_prs(sample_prs())

        self.repos = calculate_repository_statistics(
            self.classified
        )

        self.summary = summarize_tools(
            self.repos
        ).set_index("tool")

    def test_repository_pair_count(self):
        self.assertEqual(len(self.repos), 4)

    def test_pr_counts_are_preserved(self):
        self.assertEqual(
            self.repos["total_prs"].sum(),
            len(self.classified),
        )

    def test_cochange_counts_are_preserved(self):
        self.assertEqual(
            self.repos["spec_code_prs"].sum(),
            self.classified["touches_code"].sum(),
        )

    def test_spec_only_counts(self):
        self.assertTrue(
            (
                self.repos["spec_code_prs"]
                + self.repos["spec_only_prs"]
                == self.repos["total_prs"]
            ).all()
        )

    def test_pr_weighted_rate(self):
        self.assertAlmostEqual(
            self.summary.loc[
                "openspec", "pr_weighted_rate_pct"
            ],
            75.0,
        )

    def test_repository_weighted_rate(self):
        self.assertAlmostEqual(
            self.summary.loc[
                "openspec", "repo_weighted_rate_pct"
            ],
            50.0,
        )

    def test_weighted_difference(self):
        self.assertAlmostEqual(
            self.summary.loc[
                "openspec", "weighted_difference_pp"
            ],
            -25.0,
        )

    def test_repository_count(self):
        self.assertEqual(
            self.summary.loc[
                "openspec", "total_repositories"
            ],
            2,
        )

    def test_largest_repository(self):
        self.assertEqual(
            self.summary.loc[
                "openspec", "largest_repository"
            ],
            "org/a",
        )

    def test_largest_repository_share(self):
        self.assertAlmostEqual(
            self.summary.loc[
                "openspec", "largest_repo_share_pct"
            ],
            75.0,
        )

    def test_top_three_repository_share(self):
        self.assertAlmostEqual(
            self.summary.loc[
                "openspec", "top_3_repo_share_pct"
            ],
            100.0,
        )

    def test_hhi(self):
        self.assertAlmostEqual(
            self.summary.loc[
                "openspec",
                "repository_concentration_hhi",
            ],
            0.625,
        )

    def test_effective_repository_count(self):
        self.assertAlmostEqual(
            self.summary.loc[
                "openspec",
                "effective_repository_count",
            ],
            1.6,
        )

    def test_equal_repository_sizes(self):
        self.assertAlmostEqual(
            self.summary.loc[
                "speckit",
                "effective_repository_count",
            ],
            2.0,
        )

    def test_single_repository(self):
        subset = self.repos.iloc[[0]]

        result = summarize_tools(subset).iloc[0]

        self.assertAlmostEqual(
            result["effective_repository_count"],
            1.0,
        )

        self.assertAlmostEqual(
            result["largest_repo_share_pct"],
            100.0,
        )

        self.assertAlmostEqual(
            result["pr_weighted_rate_pct"],
            result["repo_weighted_rate_pct"],
        )

    def test_duplicate_classified_records_rejected(self):
        duplicate = pd.concat(
            [self.classified, self.classified.iloc[[0]]],
            ignore_index=True,
        )

        with self.assertRaises(ValueError):
            calculate_repository_statistics(duplicate)

    def test_empty_classification_rejected(self):
        with self.assertRaises(ValueError):
            calculate_repository_statistics(
                self.classified.iloc[:0]
            )


class TestBootstrap(unittest.TestCase):

    def test_reproducibility(self):
        repos = sample_repositories()

        first = bootstrap_tool(
            repos, iterations=500, seed=42
        )

        second = bootstrap_tool(
            repos, iterations=500, seed=42
        )

        pd.testing.assert_frame_equal(first, second)

    def test_input_order_independence(self):
        repos = sample_repositories()

        shuffled = repos.sample(
            frac=1, random_state=7
        )

        first = bootstrap_tool(
            repos, iterations=500, seed=42
        )

        second = bootstrap_tool(
            shuffled, iterations=500, seed=42
        )

        pd.testing.assert_frame_equal(first, second)

    def test_interval_bounds(self):
        result = bootstrap_tool(
            sample_repositories(),
            iterations=500,
        )

        self.assertTrue(
            result["ci95_lower_pct"].ge(0).all()
        )

        self.assertTrue(
            result["ci95_upper_pct"].le(100).all()
        )

        self.assertTrue(
            (
                result["ci95_lower_pct"]
                <= result["ci95_upper_pct"]
            ).all()
        )

    def test_point_estimates(self):
        repos = sample_repositories()

        result = bootstrap_tool(
            repos, iterations=500
        ).set_index("estimator")

        expected_pr = (
            100 * repos["spec_code_prs"].sum()
            / repos["total_prs"].sum()
        )

        expected_repo = (
            100 * (
                repos["spec_code_prs"]
                / repos["total_prs"]
            ).mean()
        )

        self.assertAlmostEqual(
            result.loc["PR-weighted", "estimate_pct"],
            expected_pr,
        )

        self.assertAlmostEqual(
            result.loc[
                "Repository-weighted", "estimate_pct"
            ],
            expected_repo,
        )

    def test_constant_rates(self):
        repos = sample_repositories()
        repos["spec_code_prs"] = 8

        result = bootstrap_tool(
            repos, iterations=500
        )

        np.testing.assert_allclose(
            result["estimate_pct"], 80
        )

        np.testing.assert_allclose(
            result["ci95_lower_pct"], 80
        )

        np.testing.assert_allclose(
            result["ci95_upper_pct"], 80
        )

    def test_primary_threshold(self):
        result = calculate_tool_intervals(
            sample_repositories(50),
            iterations=500,
        )

        self.assertTrue(
            result["analysis_status"]
            .eq("Primary").all()
        )

    def test_exploratory_threshold(self):
        result = calculate_tool_intervals(
            sample_repositories(20),
            iterations=500,
        )

        self.assertTrue(
            result["analysis_status"]
            .eq("Exploratory").all()
        )

    def test_below_minimum_threshold(self):
        result = calculate_tool_intervals(
            sample_repositories(19),
            iterations=500,
        )

        self.assertTrue(
            result["analysis_status"]
            .eq("Insufficient repositories").all()
        )

        self.assertTrue(
            result["ci95_lower_pct"].isna().all()
        )

        self.assertTrue(
            result["ci95_upper_pct"].isna().all()
        )

        self.assertTrue(
            result["bootstrap_iterations"].eq(0).all()
        )

    def test_single_repository_no_interval(self):
        result = calculate_tool_intervals(
            sample_repositories(1),
            iterations=500,
        )

        self.assertTrue(
            result["ci95_lower_pct"].isna().all()
        )

    def test_single_repository_bootstrap_rejected(self):
        with self.assertRaises(ValueError):
            bootstrap_tool(sample_repositories(1))

    def test_invalid_iterations(self):
        with self.assertRaises(ValueError):
            bootstrap_tool(
                sample_repositories(),
                iterations=0,
            )

    def test_duplicate_repositories(self):
        repos = sample_repositories()
        repos.loc[1, "repo_name"] = repos.loc[0, "repo_name"]

        with self.assertRaises(ValueError):
            bootstrap_tool(repos)

    def test_invalid_pr_count(self):
        repos = sample_repositories()
        repos.loc[0, "total_prs"] = 0

        with self.assertRaises(ValueError):
            bootstrap_tool(repos)

    def test_invalid_success_count(self):
        repos = sample_repositories()
        repos.loc[0, "spec_code_prs"] = 11

        with self.assertRaises(ValueError):
            bootstrap_tool(repos)

    def test_invalid_counts_in_small_group(self):
        repos = sample_repositories(3)
        repos.loc[0, "spec_code_prs"] = -1

        with self.assertRaises(ValueError):
            calculate_tool_intervals(repos)


class TestIntegration(unittest.TestCase):

    def test_analysis_writes_expected_csv_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data_dir = root / "data"
            results_dir = root / "results"

            data_dir.mkdir()

            sample_prs().to_parquet(
                data_dir / "pull_requests.parquet",
                index=False,
            )

            repos, summary = analyze(
                data_dir, results_dir
            )

            repo_path = (
                results_dir
                / "tool_repository_statistics.csv"
            )

            summary_path = (
                results_dir
                / "tool_repository_summary.csv"
            )

            self.assertTrue(repo_path.is_file())
            self.assertTrue(summary_path.is_file())

            pd.testing.assert_frame_equal(
                pd.read_csv(repo_path),
                repos,
                check_dtype=False,
            )

            pd.testing.assert_frame_equal(
                pd.read_csv(summary_path),
                summary,
                check_dtype=False,
            )

    def test_all_figures_are_generated(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            repos = sample_repositories(50)

            repos["spec_only_prs"] = (
                repos["total_prs"]
                - repos["spec_code_prs"]
            )

            repos["co_change_rate_pct"] = (
                100 * repos["spec_code_prs"]
                / repos["total_prs"]
            )

            summary = summarize_tools(repos)

            intervals = calculate_tool_intervals(
                repos, iterations=500
            )

            summary.to_csv(
                root / "tool_repository_summary.csv",
                index=False,
            )

            intervals.to_csv(
                root
                / "tool_bootstrap_confidence_intervals.csv",
                index=False,
            )

            generate_plots(root, "Test")

            expected = [
                "repository_coverage.png",
                "repository_concentration.png",
                "repository_weighted_comparison.png",
                "repository_bootstrap_intervals.png",
            ]

            for filename in expected:
                path = root / "figures" / filename

                self.assertTrue(path.is_file())
                self.assertGreater(path.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()

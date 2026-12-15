import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from sensitivity_analysis import (
    validate_repositories,
    calculate_rates,
    compare_subset,
    leave_one_repository_out,
    summarize_leave_one_out,
    dominant_repository_exclusion,
    minimum_activity_sensitivity,
    analyze as analyze_sensitivity,
)

from distribution_analysis import (
    RATE_BINS,
    classify_rate,
    summarize_distribution,
    calculate_rate_distribution,
    calculate_tool_overlap,
    compare_shared_repositories,
    analyze as analyze_distribution,
)

from tool_comparison_bootstrap import (
    bootstrap_tool_difference,
    analyze as analyze_comparison,
)

from sensitivity_plots import (
    plot_tool_overlap,
    generate_plots,
)


def sample_repositories():
    return pd.DataFrame(
        [
            ("openspec", "org/a", 10, 8),
            ("openspec", "org/b", 5, 0),
            ("openspec", "org/c", 1, 1),
            ("speckit", "org/a", 4, 2),
            ("speckit", "org/d", 6, 6),
            ("moai", "org/e", 10, 4),
        ],
        columns=[
            "tool",
            "repo_name",
            "total_prs",
            "spec_code_prs",
        ],
    )


def bootstrap_repositories():
    rows = []

    for i in range(60):

        rows.append((
            "openspec",
            f"org/repo-{i:03d}",
            10 + i % 5,
            5 + i % 6,
        ))

        rows.append((
            "speckit",
            f"org/repo-{i + 30:03d}",
            8 + i % 4,
            3 + i % 5,
        ))

    return pd.DataFrame(
        rows,
        columns=[
            "tool",
            "repo_name",
            "total_prs",
            "spec_code_prs",
        ],
    )


class TestRepositoryValidation(unittest.TestCase):

    def test_valid_input(self):
        result = validate_repositories(
            sample_repositories()
        )

        self.assertEqual(len(result), 6)
        self.assertIn(
            "co_change_rate_pct",
            result.columns,
        )

    def test_missing_column(self):
        data = sample_repositories().drop(
            columns=["total_prs"]
        )

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            validate_repositories(
                sample_repositories().iloc[:0]
            )

    def test_duplicate_repository(self):
        data = sample_repositories()

        data = pd.concat(
            [data, data.iloc[[0]]],
            ignore_index=True,
        )

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_missing_value(self):
        data = sample_repositories()
        data.loc[0, "repo_name"] = None

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_empty_repository_name(self):
        data = sample_repositories()
        data.loc[0, "repo_name"] = " "

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_empty_tool_name(self):
        data = sample_repositories()
        data.loc[0, "tool"] = ""

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_zero_pr_count(self):
        data = sample_repositories()
        data.loc[0, "total_prs"] = 0

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_negative_pr_count(self):
        data = sample_repositories()
        data.loc[0, "total_prs"] = -1

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_negative_success_count(self):
        data = sample_repositories()
        data.loc[0, "spec_code_prs"] = -1

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_success_exceeds_total(self):
        data = sample_repositories()
        data.loc[0, "spec_code_prs"] = 11

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_fractional_count(self):
        data = sample_repositories()
        data["total_prs"] = (
            data["total_prs"].astype(float)
        )
        data.loc[0, "total_prs"] = 10.5

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_infinite_count(self):
        data = sample_repositories()
        data["total_prs"] = (
            data["total_prs"].astype(float)
        )
        data.loc[0, "total_prs"] = np.inf

        with self.assertRaises(ValueError):
            validate_repositories(data)

    def test_input_not_modified(self):
        data = sample_repositories()
        original = data.copy(deep=True)

        validate_repositories(data)

        pd.testing.assert_frame_equal(
            data, original
        )

    def test_rate_recalculated(self):
        data = sample_repositories()
        data["co_change_rate_pct"] = -1

        result = validate_repositories(data)

        self.assertTrue(
            result["co_change_rate_pct"]
            .between(0, 100)
            .all()
        )


class TestSensitivityAnalysis(unittest.TestCase):

    def setUp(self):
        self.data = sample_repositories()

        validated = validate_repositories(
            self.data
        )

        self.openspec = validated.loc[
            validated["tool"].eq("openspec")
        ]

    def test_baseline_pr_weighted_rate(self):
        result = calculate_rates(self.openspec)

        self.assertAlmostEqual(
            result["pr_weighted_rate_pct"],
            56.25,
        )

    def test_baseline_repo_weighted_rate(self):
        result = calculate_rates(self.openspec)

        self.assertAlmostEqual(
            result["repo_weighted_rate_pct"],
            60.0,
        )

    def test_empty_subset_rates(self):
        result = calculate_rates(
            self.openspec.iloc[:0]
        )

        self.assertEqual(result["total_prs"], 0)

        self.assertTrue(
            np.isnan(result["pr_weighted_rate_pct"])
        )

        self.assertTrue(
            np.isnan(result["repo_weighted_rate_pct"])
        )

    def test_baseline_comparison(self):
        result = compare_subset(
            self.openspec,
            self.openspec,
        )

        self.assertAlmostEqual(
            result["pr_weighted_change_pp"], 0
        )

        self.assertAlmostEqual(
            result["repo_weighted_change_pp"], 0
        )

        self.assertEqual(
            result["retained_pr_pct"], 100
        )

    def test_leave_one_out_row_count(self):
        result = leave_one_repository_out(
            self.data
        )

        self.assertEqual(
            len(result), len(self.data)
        )

    def test_leave_one_out_pr_rate(self):
        result = leave_one_repository_out(
            self.data
        )

        row = result.loc[
            result["tool"].eq("openspec")
            & result["excluded_repository"].eq("org/b")
        ].iloc[0]

        self.assertEqual(row["total_prs"], 11)

        self.assertAlmostEqual(
            row["pr_weighted_rate_pct"],
            100 * 9 / 11,
        )

    def test_leave_one_out_repo_rate(self):
        result = leave_one_repository_out(
            self.data
        )

        row = result.loc[
            result["tool"].eq("openspec")
            & result["excluded_repository"].eq("org/b")
        ].iloc[0]

        self.assertAlmostEqual(
            row["repo_weighted_rate_pct"], 90
        )

    def test_single_repository_exclusion(self):
        result = leave_one_repository_out(
            self.data
        )

        row = result.loc[
            result["tool"].eq("moai")
        ].iloc[0]

        self.assertEqual(row["repositories"], 0)

        self.assertEqual(
            row["status"],
            "No repositories remaining",
        )

        self.assertTrue(
            np.isnan(row["pr_weighted_rate_pct"])
        )

    def test_influence_summary_row_count(self):
        result = summarize_leave_one_out(
            leave_one_repository_out(self.data)
        )

        self.assertEqual(
            len(result),
            2 * self.data["tool"].nunique(),
        )

    def test_most_influential_repository(self):
        result = summarize_leave_one_out(
            leave_one_repository_out(self.data)
        )

        row = result.loc[
            result["tool"].eq("openspec")
            & result["estimator"].eq("PR-weighted")
        ].iloc[0]

        self.assertEqual(
            row["most_influential_repository"],
            "org/a",
        )

        self.assertAlmostEqual(
            row["maximum_absolute_change_pp"],
            56.25 - 100 / 6,
        )

    def test_single_repository_summary(self):
        result = summarize_leave_one_out(
            leave_one_repository_out(self.data)
        )

        subset = result.loc[
            result["tool"].eq("moai")
        ]

        self.assertTrue(
            subset["status"]
            .eq("Insufficient repositories")
            .all()
        )

    def test_dominant_scenario_count(self):
        result = dominant_repository_exclusion(
            self.data
        )

        self.assertEqual(
            len(result),
            5 * self.data["tool"].nunique(),
        )

    def test_largest_repository_removed(self):
        result = dominant_repository_exclusion(
            self.data
        )

        row = result.loc[
            result["tool"].eq("openspec")
            & result["scenario"].eq("Largest 1")
        ].iloc[0]

        self.assertEqual(
            row["excluded_repositories"],
            "org/a",
        )

        self.assertEqual(row["total_prs"], 6)

    def test_largest_ten_percent_rounds_up(self):
        result = dominant_repository_exclusion(
            self.data
        )

        row = result.loc[
            result["tool"].eq("openspec")
            & result["scenario"].eq("Largest 10%")
        ].iloc[0]

        self.assertEqual(
            row["requested_exclusions"], 1
        )

    def test_exclusion_larger_than_population(self):
        result = dominant_repository_exclusion(
            self.data
        )

        row = result.loc[
            result["tool"].eq("openspec")
            & result["scenario"].eq("Largest 5")
        ].iloc[0]

        self.assertEqual(row["repositories"], 0)

        self.assertEqual(
            row["removed_repositories"], 3
        )

    def test_repository_size_tie_break(self):
        data = pd.DataFrame(
            [
                ("openspec", "org/z", 5, 4),
                ("openspec", "org/a", 5, 2),
            ],
            columns=self.data.columns,
        )

        result = dominant_repository_exclusion(
            data
        )

        row = result.loc[
            result["scenario"].eq("Largest 1")
        ].iloc[0]

        self.assertEqual(
            row["excluded_repositories"],
            "org/a",
        )

    def test_activity_threshold(self):
        result = minimum_activity_sensitivity(
            self.data
        )

        row = result.loc[
            result["tool"].eq("openspec")
            & result["minimum_prs"].eq(5)
        ].iloc[0]

        self.assertEqual(row["repositories"], 2)
        self.assertEqual(row["total_prs"], 15)

        self.assertAlmostEqual(
            row["pr_weighted_rate_pct"],
            100 * 8 / 15,
        )

        self.assertAlmostEqual(
            row["repo_weighted_rate_pct"], 40
        )

    def test_activity_empty_subset(self):
        result = minimum_activity_sensitivity(
            self.data,
            thresholds=[100],
        )

        self.assertTrue(
            result["repositories"].eq(0).all()
        )

        self.assertTrue(
            result["pr_weighted_rate_pct"]
            .isna().all()
        )

    def test_invalid_thresholds(self):
        for thresholds in [
            [],
            [0],
            [-1],
            [1.5],
            [True],
        ]:

            with self.subTest(
                thresholds=thresholds
            ):

                with self.assertRaises(ValueError):
                    minimum_activity_sensitivity(
                        self.data,
                        thresholds=thresholds,
                    )

    def test_threshold_deduplication(self):
        result = minimum_activity_sensitivity(
            self.data,
            thresholds=[5, 1, 5],
        )

        self.assertEqual(
            len(result),
            2 * self.data["tool"].nunique(),
        )

    def test_activity_coverage_monotonic(self):
        result = minimum_activity_sensitivity(
            self.data
        )

        for _, group in result.groupby("tool"):

            self.assertTrue(
                group["repositories"]
                .is_monotonic_decreasing
            )

            self.assertTrue(
                group["total_prs"]
                .is_monotonic_decreasing
            )

    def test_sensitivity_order_independence(self):
        original = leave_one_repository_out(
            self.data
        )

        shuffled = leave_one_repository_out(
            self.data.sample(
                frac=1,
                random_state=42,
            )
        )

        pd.testing.assert_frame_equal(
            original, shuffled
        )


class TestDistributionAnalysis(unittest.TestCase):

    def setUp(self):
        self.data = sample_repositories()

    def test_rate_bin_boundaries(self):
        cases = [
            (0, "0%"),
            (0.01, "(0%, 20%)"),
            (19.99, "(0%, 20%)"),
            (20, "[20%, 40%)"),
            (40, "[40%, 60%)"),
            (60, "[60%, 80%)"),
            (80, "[80%, 100%)"),
            (99.99, "[80%, 100%)"),
            (100, "100%"),
        ]

        for rate, expected in cases:

            with self.subTest(rate=rate):

                self.assertEqual(
                    classify_rate(rate),
                    expected,
                )

    def test_distribution_mean(self):
        result = summarize_distribution(
            self.data
        )

        row = result.loc[
            result["tool"].eq("openspec")
        ].iloc[0]

        self.assertAlmostEqual(
            row["mean_rate_pct"], 60
        )

        self.assertAlmostEqual(
            row["median_rate_pct"], 80
        )

    def test_distribution_extreme_rates(self):
        result = summarize_distribution(
            self.data
        )

        row = result.loc[
            result["tool"].eq("openspec")
        ].iloc[0]

        self.assertEqual(
            row["zero_cochange_repositories"], 1
        )

        self.assertEqual(
            row["complete_cochange_repositories"], 1
        )

        self.assertEqual(
            row["high_cochange_repositories"], 2
        )

    def test_single_pr_repository_count(self):
        result = summarize_distribution(
            self.data
        )

        row = result.loc[
            result["tool"].eq("openspec")
        ].iloc[0]

        self.assertEqual(
            row["single_pr_repositories"], 1
        )

    def test_single_repository_std_undefined(self):
        result = summarize_distribution(
            self.data
        )

        row = result.loc[
            result["tool"].eq("moai")
        ].iloc[0]

        self.assertTrue(
            np.isnan(row["std_rate_pct"])
        )

    def test_distribution_bin_count(self):
        result = calculate_rate_distribution(
            self.data
        )

        self.assertEqual(
            len(result),
            len(RATE_BINS)
            * self.data["tool"].nunique(),
        )

    def test_distribution_percentages_sum(self):
        result = calculate_rate_distribution(
            self.data
        )

        for _, group in result.groupby("tool"):

            self.assertAlmostEqual(
                group["repository_pct"].sum(),
                100,
            )

            self.assertAlmostEqual(
                group["pr_pct"].sum(),
                100,
            )

    def test_distribution_counts_preserved(self):
        result = calculate_rate_distribution(
            self.data
        )

        self.assertEqual(
            result["repositories"].sum(),
            len(self.data),
        )

        self.assertEqual(
            result["total_prs"].sum(),
            self.data["total_prs"].sum(),
        )

    def test_overlap_pair_count(self):
        result = calculate_tool_overlap(
            self.data
        )

        self.assertEqual(len(result), 3)

    def test_shared_repository_count(self):
        result = calculate_tool_overlap(
            self.data
        )

        row = result.loc[
            result["tool_1"].eq("openspec")
            & result["tool_2"].eq("speckit")
        ].iloc[0]

        self.assertEqual(
            row["shared_repositories"], 1
        )

        self.assertEqual(
            row["union_repositories"], 4
        )

        self.assertAlmostEqual(
            row["jaccard_pct"], 25
        )

    def test_overlap_shared_pr_counts(self):
        result = calculate_tool_overlap(
            self.data
        )

        row = result.loc[
            result["tool_1"].eq("openspec")
            & result["tool_2"].eq("speckit")
        ].iloc[0]

        self.assertEqual(
            row["tool_1_shared_prs"], 10
        )

        self.assertEqual(
            row["tool_2_shared_prs"], 4
        )

    def test_zero_overlap_preserved(self):
        result = calculate_tool_overlap(
            self.data
        )

        self.assertEqual(
            result["shared_repositories"]
            .eq(0).sum(),
            2,
        )

    def test_shared_repository_difference(self):
        result = compare_shared_repositories(
            self.data
        )

        self.assertEqual(len(result), 1)

        row = result.iloc[0]

        self.assertEqual(
            row["repo_name"], "org/a"
        )

        self.assertAlmostEqual(
            row["difference_pp"], 30
        )

    def test_no_shared_repository_comparison(self):
        subset = self.data.loc[
            self.data["tool"].isin(
                ["moai", "openspec"]
            )
        ]

        result = compare_shared_repositories(
            subset
        )

        self.assertTrue(result.empty)

        self.assertIn(
            "difference_pp", result.columns
        )

    def test_overlap_order_independence(self):
        first = calculate_tool_overlap(
            self.data
        )

        second = calculate_tool_overlap(
            self.data.sample(
                frac=1,
                random_state=42,
            )
        )

        pd.testing.assert_frame_equal(
            first, second
        )


class TestJointBootstrap(unittest.TestCase):

    def setUp(self):
        self.data = bootstrap_repositories()

    def test_summary_and_sample_counts(self):
        summary, samples = (
            bootstrap_tool_difference(
                self.data,
                iterations=200,
            )
        )

        self.assertEqual(len(summary), 2)
        self.assertEqual(len(samples), 200)

    def test_repository_union_and_overlap(self):
        summary, _ = bootstrap_tool_difference(
            self.data,
            iterations=100,
        )

        self.assertTrue(
            summary["shared_repositories"]
            .eq(30).all()
        )

        self.assertTrue(
            summary["union_repositories"]
            .eq(90).all()
        )

    def test_pr_weighted_point_estimate(self):
        summary, _ = bootstrap_tool_difference(
            self.data,
            iterations=100,
        )

        rates = {}

        for tool, group in self.data.groupby("tool"):

            rates[tool] = (
                100 * group["spec_code_prs"].sum()
                / group["total_prs"].sum()
            )

        expected = (
            rates["openspec"] - rates["speckit"]
        )

        row = summary.loc[
            summary["estimator"].eq("PR-weighted")
        ].iloc[0]

        self.assertAlmostEqual(
            row["difference_pp"], expected
        )

    def test_repo_weighted_point_estimate(self):
        summary, _ = bootstrap_tool_difference(
            self.data,
            iterations=100,
        )

        data = validate_repositories(self.data)

        rates = data.groupby("tool")[
            "co_change_rate_pct"
        ].mean()

        row = summary.loc[
            summary["estimator"]
            .eq("Repository-weighted")
        ].iloc[0]

        self.assertAlmostEqual(
            row["difference_pp"],
            rates["openspec"] - rates["speckit"],
        )

    def test_reproducible_seed(self):
        first, first_samples = (
            bootstrap_tool_difference(
                self.data,
                iterations=100,
                seed=42,
            )
        )

        second, second_samples = (
            bootstrap_tool_difference(
                self.data,
                iterations=100,
                seed=42,
            )
        )

        pd.testing.assert_frame_equal(
            first, second
        )

        pd.testing.assert_frame_equal(
            first_samples, second_samples
        )

    def test_input_order_independence(self):
        first, first_samples = (
            bootstrap_tool_difference(
                self.data,
                iterations=100,
            )
        )

        second, second_samples = (
            bootstrap_tool_difference(
                self.data.sample(
                    frac=1,
                    random_state=12,
                ),
                iterations=100,
            )
        )

        pd.testing.assert_frame_equal(
            first, second
        )

        pd.testing.assert_frame_equal(
            first_samples, second_samples
        )

    def test_identical_tools_joint_resampling(self):
        first = self.data.loc[
            self.data["tool"].eq("openspec")
        ].copy()

        second = first.copy()
        second["tool"] = "speckit"

        data = pd.concat(
            [first, second],
            ignore_index=True,
        )

        summary, samples = (
            bootstrap_tool_difference(
                data,
                iterations=200,
            )
        )

        self.assertTrue(
            np.allclose(
                samples[
                    "pr_weighted_difference_pp"
                ],
                0,
            )
        )

        self.assertTrue(
            np.allclose(
                samples[
                    "repo_weighted_difference_pp"
                ],
                0,
            )
        )

        self.assertTrue(
            summary["interval_contains_zero"].all()
        )

    def test_complete_difference(self):
        data = self.data.copy()

        mask = data["tool"].eq("openspec")

        data.loc[mask, "spec_code_prs"] = (
            data.loc[mask, "total_prs"]
        )

        data.loc[~mask, "spec_code_prs"] = 0

        summary, samples = (
            bootstrap_tool_difference(
                data,
                iterations=100,
            )
        )

        self.assertTrue(
            np.allclose(
                summary["difference_pp"], 100
            )
        )

        self.assertTrue(
            np.allclose(
                summary["ci95_lower_pp"], 100
            )
        )

        self.assertTrue(
            np.allclose(
                summary["ci95_upper_pp"], 100
            )
        )

        self.assertFalse(
            summary["interval_contains_zero"].any()
        )

    def test_reversing_tools_reverses_difference(self):
        first, _ = bootstrap_tool_difference(
            self.data,
            iterations=100,
        )

        second, _ = bootstrap_tool_difference(
            self.data,
            tool_1="speckit",
            tool_2="openspec",
            iterations=100,
        )

        np.testing.assert_allclose(
            first["difference_pp"],
            -second["difference_pp"],
        )

        np.testing.assert_allclose(
            first["ci95_lower_pp"],
            -second["ci95_upper_pp"],
        )

    def test_percentile_interval_correctness(self):
        summary, samples = (
            bootstrap_tool_difference(
                self.data,
                iterations=200,
            )
        )

        columns = {
            "PR-weighted":
                "pr_weighted_difference_pp",
            "Repository-weighted":
                "repo_weighted_difference_pp",
        }

        for _, row in summary.iterrows():

            lower, upper = np.percentile(
                samples[columns[row["estimator"]]],
                [2.5, 97.5],
            )

            self.assertAlmostEqual(
                row["ci95_lower_pp"], lower
            )

            self.assertAlmostEqual(
                row["ci95_upper_pp"], upper
            )

    def test_bootstrap_difference_bounds(self):
        _, samples = bootstrap_tool_difference(
            self.data,
            iterations=200,
        )

        for column in [
            "pr_weighted_difference_pp",
            "repo_weighted_difference_pp",
        ]:

            self.assertTrue(
                samples[column]
                .between(-100, 100)
                .all()
            )

    def test_reject_same_tool(self):
        with self.assertRaises(ValueError):
            bootstrap_tool_difference(
                self.data,
                tool_1="openspec",
                tool_2="openspec",
            )

    def test_reject_missing_tool(self):
        with self.assertRaises(ValueError):
            bootstrap_tool_difference(
                self.data,
                tool_2="missing",
            )

    def test_reject_insufficient_coverage(self):
        with self.assertRaises(ValueError):
            bootstrap_tool_difference(
                sample_repositories()
            )

    def test_reject_invalid_iterations(self):
        for iterations in [0, -1, 1.5, True]:

            with self.subTest(
                iterations=iterations
            ):

                with self.assertRaises(ValueError):
                    bootstrap_tool_difference(
                        self.data,
                        iterations=iterations,
                    )


class TestExtendedIntegration(unittest.TestCase):

    def test_overlap_plot_read_only_regression(self):
        overlap = calculate_tool_overlap(
            sample_repositories()
        )

        with tempfile.TemporaryDirectory() as tmp:

            path = Path(tmp) / "overlap.png"

            plot_tool_overlap(
                overlap,
                path,
                "Test",
            )

            self.assertTrue(path.is_file())

            self.assertGreater(
                path.stat().st_size, 0
            )

    def test_full_extended_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:

            directory = Path(tmp)

            bootstrap_repositories().to_csv(
                directory
                / "tool_repository_statistics.csv",
                index=False,
            )

            analyze_sensitivity(directory)
            analyze_distribution(directory)

            analyze_comparison(
                directory,
                iterations=200,
                seed=42,
            )

            generate_plots(
                directory,
                "Test",
            )

            expected_csvs = [
                "leave_one_repository_out.csv",
                "repository_influence_summary.csv",
                "dominant_repository_exclusion.csv",
                "minimum_activity_sensitivity.csv",
                "repository_distribution_summary.csv",
                "repository_rate_distribution.csv",
                "tool_repository_overlap.csv",
                "shared_repository_comparison.csv",
                "tool_difference_bootstrap.csv",
                "tool_difference_bootstrap_samples.csv",
            ]

            expected_figures = [
                "repository_influence.png",
                "dominant_repository_sensitivity.png",
                "minimum_activity_sensitivity.png",
                "repository_rate_distribution.png",
                "tool_repository_overlap.png",
                "tool_difference_bootstrap.png",
            ]

            for filename in expected_csvs:

                path = directory / filename

                self.assertTrue(path.is_file())

                self.assertGreater(
                    path.stat().st_size, 0
                )

            for filename in expected_figures:

                path = (
                    directory / "figures" / filename
                )

                self.assertTrue(path.is_file())

                self.assertGreater(
                    path.stat().st_size, 0
                )


if __name__ == "__main__":
    unittest.main()

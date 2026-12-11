"""Check path arithmetic, weighting and statistical diagnostics with synthetic inputs."""

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from stellantis_research.fundamental import correlation_matrix, persistent_shocks, simulate, weighted_quantile
from stellantis_research.inputs import CONFIG, FIXTURE, read_inputs
from stellantis_research.market_validation import ewma_path, load_prices, moving_block_returns, risk_measures, run
from stellantis_research.underwriting import deterministic_distribution, transfer_cash_paths, valuations


PARAMS = json.loads(CONFIG.read_text(encoding="utf-8"))


class FundamentalTests(unittest.TestCase):
    def test_quantile_retains_probability_atoms(self):
        result = weighted_quantile(np.array([0.0, 4.0, 0.0, 20.0]), np.array([.15, .4, .3, .15]),
                                   np.array([.45, .45001, .85, .85001, 1.0]))
        np.testing.assert_array_equal(result, [0, 4, 4, 20, 20])

    def test_configured_correlation_and_persistence(self):
        cfg = PARAMS["fundamental"]
        expected = correlation_matrix(cfg)
        np.testing.assert_allclose(np.diag(expected), 1)
        self.assertGreater(np.linalg.eigvalsh(expected).min(), 0)
        iid = np.random.default_rng(123).standard_normal((40_000, 3, len(expected)))
        path = persistent_shocks(iid, cfg)
        np.testing.assert_allclose(np.corrcoef(path[:, 0], rowvar=False), expected, atol=.025)
        self.assertAlmostEqual(np.corrcoef(path[:, 0, 0], path[:, 1, 0])[0, 1], cfg["ar1"], delta=.02)

    def test_synthetic_zero_shock_reconciles_and_funding_limits_bind(self):
        cfg = PARAMS["fundamental"]
        data = read_inputs(FIXTURE)
        a0, v0 = data["upstream"]["annual"], data["upstream"]["valuation"]
        a, v = data["corrected"]["annual"], data["corrected"]["valuation"]
        inputs, controls, funding = (data[key] for key in ("volume_anchors", "controls", "financing"))
        zero = np.zeros((1, len(data["years"]) - 1, len(cfg["factor_loadings"])))
        path, _, reverse, audit = simulate(zero, a0, v0, inputs, controls, cfg)
        for field in ("na_aoi", "group_aoi", "unlevered_fcf"):
            np.testing.assert_allclose(path[field][0], a0[field][1:], atol=1e-7, rtol=0)
        corrected = transfer_cash_paths(path, path, a, funding, controls, cfg, zero)
        for model_key, anchor_key in (("industrial_fcf", "industrial_fcf"),
                                      ("spendable_cash", "spendable"), ("net_cash", "net_financial_position")):
            np.testing.assert_allclose(corrected[model_key][0], a[anchor_key][1:], atol=1e-7, rtol=0)
        _, anchors, _, _ = valuations(corrected, reverse, reverse, a, v, v0, controls, cfg, funding)
        for key, expected in data["zero_shock_valuation"].items():
            self.assertAlmostEqual(expected, anchors[key][0], places=9)
        self.assertLess(max(audit.values()), 1e-7)

        adverse = zero.copy()
        adverse[:, :, list(cfg["factor_loadings"]).index("demand")] = -3
        restricted = {**cfg, "refinancing_center": 0, "committed_line_access_fraction": 0,
                      "maximum_equity_cash_per_year_eurm": 0}
        stressed, _, _, checks = simulate(adverse, a0, v0, inputs, controls, restricted)
        self.assertEqual(stressed["equity_cash"].max(), 0)
        self.assertEqual(stressed["rcf_draw"].max(), 0)
        self.assertGreater(stressed["shortfall"][0, -1], 0)
        self.assertTrue((np.diff(stressed["funding_gap_to_date"], axis=1) >= 0).all())
        self.assertLess(max(checks.values()), 1e-7)

    def test_exact_scenario_moments_and_resample_use_supplied_weights(self):
        scenario = pd.DataFrame({"scenario": ["A", "B"], "weight": [.75, .25],
                                 "cash": [-3.0, 5.0], "value": [0.0, 4.0]})
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            deterministic_distribution(scenario, 987, 20000, out)
            stats = pd.read_csv(out / "exact_scenario_distribution.csv").set_index("metric")
            cross = pd.read_csv(out / "exact_scenario_covariance.csv").set_index("metric")
            self.assertEqual(stats.at["cash", "exact_mean"], -1)
            self.assertEqual(stats.at["cash", "variance"], 12)
            self.assertEqual(stats.at["cash", "p50"], -3)
            self.assertEqual(cross.at["value", "cash"], 6)
            self.assertLess(abs(stats.at["cash", "resample_mean"] + 1), .10)

    def test_rejects_inconsistent_shipment_anchors(self):
        data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        data["volume_anchors"]["wholesale"][2] += 1
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid_input.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "Input wholesale bridge"):
                read_inputs(path)


class MarketTests(unittest.TestCase):
    def test_fractional_tail(self):
        var, es = risk_measures([-.40, -.10, .02, .06, .12], .70)
        self.assertAlmostEqual(var, .10)
        self.assertAlmostEqual(es, .30)

    def test_single_day_block_uses_all_dates(self):
        log_moves = np.array([-.01, -.02, .03, .04, .05])
        result = moving_block_returns(log_moves, 5, 1, 1_000, np.random.default_rng(1))
        np.testing.assert_allclose(np.unique(result), np.unique(np.expm1(log_moves)))

    def test_ewma_forecast_is_known_before_each_return(self):
        result = ewma_path(np.array([.10, .20, .90]), .9, .02)
        altered = ewma_path(np.array([.10, .20, .01]), .9, .02)
        np.testing.assert_array_equal(result[:-1], altered[:-1])
        self.assertNotEqual(result[-1], altered[-1])

    def test_cutoff_and_duplicate_dates(self):
        metadata = dict(symbol="TEST", exchange="TEST", currency="EUR", source_url="https://example.org", adjustment="test fixture")
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "fixture.csv"
            file.write_text("date,adjusted_close\n2026-12-09,10\n2026-12-10,11\n2026-12-11,100\n", encoding="utf-8")
            cutoff = pd.Timestamp("2026-12-10")
            self.assertEqual(load_prices(file, metadata, cutoff).tolist(), [10, 11])
            with file.open("a", encoding="utf-8") as output:
                output.write("2026-12-09,10\n")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                load_prices(file, metadata, cutoff)

    def test_return_pipeline_without_publishing_fixture_estimates(self):
        rng = np.random.default_rng(83)
        dates = pd.bdate_range("2024-01-02", periods=330)
        benchmark_moves = rng.normal(0, .012, len(dates))
        moves = 1.4 * benchmark_moves + rng.standard_t(4, len(dates)) * .003
        prices = pd.Series(20 * np.exp(np.cumsum(moves)), index=dates, name="TEST")
        benchmark = pd.Series(1000 * np.exp(np.cumsum(benchmark_moves)), index=dates, name="TEST BENCHMARK")
        cfg = {**PARAMS["market"], "seed": 1}
        metadata = dict(symbol="TEST", exchange="TEST", currency="EUR", adjustment="test fixture")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            summary, _ = run(prices, benchmark, cfg, metadata, path, 1_000, dates[-1])
            self.assertAlmostEqual(summary["beta"], 1.4, delta=.12)
            self.assertTrue(summary["reaches_cutoff"])
            tails = pd.read_csv(path / "market_return_var_es.csv")
            self.assertTrue((tails["loss_es"] >= tails["loss_var"] - 1e-10).all())
            self.assertEqual(len(tails), 24)
            self.assertTrue((path / "market_return_benchmark.png").is_file())

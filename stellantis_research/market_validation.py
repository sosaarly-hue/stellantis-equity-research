"""Adjusted-price diagnostics and separate, drift-neutral return benchmarks."""

import argparse
import hashlib
import json
from pathlib import Path

from .fundamental import chart_style, save_table

ROOT = Path(__file__).resolve().parents[1]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.api import OLS, add_constant
from statsmodels.stats.diagnostic import acorr_ljungbox


def load_prices(path, metadata, cutoff):
    frame = pd.read_csv(path, encoding="utf-8-sig")
    if not {"date", "adjusted_close"}.issubset(frame):
        raise ValueError(f"{path.name} needs date and adjusted_close columns")
    required = ("symbol", "exchange", "source_url", "adjustment")
    if metadata.get("currency") != "EUR" or any(not metadata.get(key) for key in required):
        raise ValueError("Declare symbol, exchange, EUR currency, source URL, and adjustment convention")
    frame["date"] = pd.to_datetime(frame["date"], format="%Y-%m-%d", errors="raise")
    frame["adjusted_close"] = pd.to_numeric(frame["adjusted_close"], errors="raise")
    if not np.isfinite(frame["adjusted_close"]).all() or (frame["adjusted_close"] <= 0).any():
        raise ValueError("Adjusted closes must be positive and finite")
    if frame["date"].isna().any() or frame["date"].duplicated().any() or (frame["date"].dt.day_of_week > 4).any():
        raise ValueError("Missing dates, duplicate dates or weekend observations require source review")
    frame = frame.loc[frame["date"] <= cutoff].sort_values("date").set_index("date")
    return frame["adjusted_close"].rename(metadata["symbol"])


def moving_block_returns(centered, block, horizon, n, rng):
    """Ordinary overlapping blocks sampled with replacement. No year-end wraparound."""
    if not 1 <= block <= len(centered):
        raise ValueError("Block length must fit the training history")
    cumulative = np.zeros(n)
    for offset in range(0, horizon, block):
        length = min(block, horizon - offset)
        starts = rng.integers(0, len(centered) - length + 1, size=n)
        cumulative += centered[starts[:, None] + np.arange(length)].sum(axis=1)
    return np.expm1(cumulative)


def risk_measures(simple_returns, confidence):
    loss = np.sort(-np.asarray(simple_returns))[::-1]
    count = (1 - confidence) * len(loss)
    if not 0 < count < len(loss):
        raise ValueError("Confidence level and draw count must define a nonempty loss tail")
    whole = int(count)
    expected_shortfall = (loss[:whole].sum() + (count - whole) * loss[whole]) / count
    var = np.quantile(loss, confidence, method="inverted_cdf")
    return var, expected_shortfall


def ewma_path(returns, decay, initial):
    """At index t the forecast only uses inputs dated before t."""
    variance = np.empty(len(returns) + 1)
    variance[0] = initial
    for t, value in enumerate(returns):
        variance[t + 1] = decay * variance[t] + (1 - decay) * value ** 2
    return variance


def ewma_t_simulation(initial, decay, df, horizon, draws, rng):
    variance = np.full(draws, initial)
    cumulative = np.zeros(draws)
    for _ in range(horizon):
        standardized = rng.standard_t(df, size=draws) * np.sqrt((df - 2) / df)
        period = standardized * np.sqrt(variance)
        cumulative += period
        variance = decay * variance + (1 - decay) * period ** 2
    with np.errstate(over="ignore"):
        return np.expm1(cumulative)


def source_gap_table(series, cutoff):
    weekdays = pd.bdate_range(series.index.min(), cutoff)
    absent = weekdays.difference(series.index)
    return pd.DataFrame({"missing_weekday": absent.strftime("%Y-%m-%d"),
                         "status": "unclassified_weekday_gap_including_exchange_holidays"})


def run(prices, benchmark, cfg, metadata, out, draws, cutoff):
    if len(prices) < cfg["minimum_prices"]:
        raise ValueError(f"Need at least {cfg['minimum_prices']} verified adjusted closes. Received {len(prices)}.")
    log_price = np.log(prices)
    returns = log_price.diff().dropna()
    x = returns.to_numpy()
    periods = cfg["periods_in_year"]
    rolling = pd.DataFrame({"date": prices.index, "adjusted_close": prices.values,
                            "drawdown": (prices / prices.cummax() - 1).values})
    for window in cfg["rolling_windows"]:
        rolling[f"annual_vol_{window}d"] = returns.rolling(window).std().mul(np.sqrt(periods)).reindex(prices.index).values
    save_table(out, "market_rolling_diagnostics", rolling)
    save_table(out, "market_missing_weekday_audit", source_gap_table(prices, cutoff))

    lb = acorr_ljungbox(x, lags=[5, 10], return_df=True)
    lb_sq = acorr_ljungbox(x**2, lags=[5, 10], return_df=True)
    neg, pos = x[x < 0], x[x > 0]
    downside = np.sum(np.minimum(x, 0)**2) / np.sum(x**2)
    lbskew = stats.jarque_bera(x)
    summary = {"symbol": metadata["symbol"], "exchange": metadata["exchange"], "currency": metadata["currency"],
               "adjustment": metadata["adjustment"], "price_count": len(prices), "return_count": len(x),
               "first_close": str(prices.index[0].date()), "last_close": str(prices.index[-1].date()),
               "reaches_cutoff": bool(prices.index[-1] == cutoff), "annualized_volatility": x.std(ddof=1) * np.sqrt(periods),
               "daily_mean_log_return_diagnostic": x.mean(), "skewness": stats.skew(x, bias=False),
               "excess_kurtosis": stats.kurtosis(x, bias=False), "jarque_bera_p": lbskew.pvalue,
               "max_drawdown": rolling["drawdown"].min(), "peak_to_trough_end": str(prices.index[rolling["drawdown"].idxmin()].date()),
               "lag1_return_autocorrelation": returns.autocorr(1), "lag1_squared_autocorrelation": (returns**2).autocorr(1),
               "ljung_box_return_p10": lb.loc[10, "lb_pvalue"], "ljung_box_squared_p10": lb_sq.loc[10, "lb_pvalue"],
               "downside_semivariance_share": downside, "negative_return_frequency": np.mean(x < 0),
               "negative_day_mean_log_return": neg.mean() if neg.size else np.nan,
               "positive_day_mean_log_return": pos.mean() if pos.size else np.nan,
               "corr_return_next_abs_return": np.corrcoef(x[:-1], np.abs(x[1:]))[0, 1]}
    if benchmark is not None:
        joint = pd.concat([prices, benchmark], axis=1, join="inner").dropna()
        joint_returns = np.log(joint).diff().dropna()
        if len(joint_returns) >= 70:
            result = OLS(joint_returns.iloc[:, 0], add_constant(joint_returns.iloc[:, 1])).fit(
                cov_type="HAC", cov_kwds={"maxlags": 5})
            low, high = result.conf_int().iloc[1]
            summary.update(beta=float(result.params.iloc[1]), beta_low=low, beta_high=high,
                           beta_n=len(joint_returns), beta_r_squared=result.rsquared, beta_benchmark=benchmark.name)
        else:
            summary.update(beta_n=len(joint_returns), beta_status="insufficient_common_return_dates")
    else:
        summary.update(beta_status="verified_benchmark_unavailable")
    save_table(out, "market_descriptive_statistics", pd.DataFrame([summary]))
    save_table(out, "market_autocorrelation", pd.DataFrame([
        {"lag": lag, "log_returns": returns.autocorr(lag), "squared_log_returns": (returns**2).autocorr(lag)}
        for lag in range(1, 21)]))

    # Exploratory variance split using the profile Gaussian likelihood at zero mean.
    candidates = range(max(30, len(x) // 5), min(len(x) - 29, 4 * len(x) // 5 + 1))
    splits = [(cut, cut * np.log(np.mean(x[:cut]**2)) + (len(x) - cut) * np.log(np.mean(x[cut:]**2))) for cut in candidates]
    split, loss = min(splits, key=lambda item: item[1])
    unsplit_loss = len(x) * np.log(np.mean(x**2))
    save_table(out, "market_exploratory_variance_split", pd.DataFrame([{
        "candidate_date": returns.index[split].date(), "pre_annual_vol": x[:split].std(ddof=1) * np.sqrt(periods),
        "post_annual_vol": x[split:].std(ddof=1) * np.sqrt(periods),
        "profile_likelihood_gain": unsplit_loss - loss, "bic_gain_after_split_penalty": unsplit_loss - loss - 2*np.log(len(x)),
        "interpretation": "exploratory break candidate; serial dependence and date selection preclude ordinary p-values"}]))

    split_at = int(len(x) * (1 - cfg["holdout_fraction"]))
    train, holdout = x[:split_at], x[split_at:]
    decay = cfg["ewma_decay"]
    # Initialize from the first 30 training returns and use only later training shocks to fit tails.
    initial = np.mean(train[:30] ** 2)
    forecast = ewma_path(x[30:], decay, initial)
    train_standardized = train[30:] / np.sqrt(forecast[:len(train) - 30])
    holdout_var = forecast[split_at-30:len(x)-30]
    config_uses_t = len(train) >= cfg["minimum_train_for_student_t"] and stats.kurtosis(train_standardized) > 0.5
    df = float(np.clip(stats.t.fit(train_standardized, floc=0)[0], 3.1, 80)) if config_uses_t else None
    out_sample = []
    center_train = train - train.mean()
    for alpha in [0.05, 0.01]:
        normal = np.sqrt(holdout_var) * stats.norm.ppf(alpha)
        methods = {"unconditional_block_train_one_day": (np.full(len(holdout), np.quantile(center_train, alpha)), np.full(len(holdout), np.var(center_train))),
                   "ewma_gaussian": (normal, holdout_var)}
        if df is not None:
            methods["ewma_student_t"] = (np.sqrt(holdout_var) * stats.t.ppf(alpha, df) * np.sqrt((df - 2) / df), holdout_var)
        for name, (q, var) in methods.items():
            exceptions = int(np.sum(holdout < q))
            out_sample.append({"model": name, "alpha": alpha, "oos_first": returns.index[split_at].date(),
                               "oos_last": returns.index[-1].date(), "n": len(holdout), "exceptions": exceptions,
                               "exception_rate": exceptions / len(holdout),
                               "iid_binomial_p_descriptive": stats.binomtest(exceptions, len(holdout), alpha).pvalue,
                               "pinball_loss": np.mean((alpha - (holdout < q)) * (holdout - q)),
                               "qlike": np.mean(np.log(var) + holdout**2 / var), "t_df_training_only": df if name.endswith("student_t") else np.nan})
    save_table(out, "market_out_of_sample", pd.DataFrame(out_sample))

    rng = np.random.default_rng(np.random.SeedSequence([cfg["seed"], 2]))
    centered = x - x.mean()
    results = []
    sampled = {}
    for horizon in cfg["horizons"]:
        for block in cfg["block_lengths"]:
            sampled[(f"moving_block_{block}d", horizon)] = moving_block_returns(centered, block, horizon, draws, rng)
        if df is not None:
            sampled[("ewma_student_t", horizon)] = ewma_t_simulation(forecast[-1], decay, df, horizon, draws, rng)
        else:
            # Gaussian EWMA benchmark at the last forecast daily variance, held flat over horizon.
            sampled[("flat_latest_ewma_gaussian", horizon)] = np.expm1(rng.normal(0, np.sqrt(horizon * forecast[-1]), draws))
    for (name, horizon), vals in sampled.items():
        for level in cfg["loss_confidence_levels"]:
            var, es = risk_measures(vals, level)
            blocks = np.array_split(vals, 10)
            replica = np.array([risk_measures(block, level) for block in blocks])
            var_mcse, es_mcse = replica.std(axis=0, ddof=1) / np.sqrt(len(blocks))
            results.append({"model": name, "horizon_trading_days": horizon, "draws": len(vals),
                            "confidence": level, "loss_var": var, "loss_es": es, "var_mcse": var_mcse,
                            "es_mcse": es_mcse, "median_return": np.median(vals),
                            # A Student-t log return has no finite exponential moment.
                            "mean_return": np.nan if name == "ewma_student_t" else np.mean(vals)})
    save_table(out, "market_return_var_es", pd.DataFrame(results))
    plot_market(out, prices, rolling, sampled, cfg, metadata)
    return summary, df


def plot_market(out, prices, rolling, sampled, cfg, metadata):
    chart_style()
    title = f"{metadata['symbol']} · {metadata['exchange']}"
    blue, red = "#176C8C", "#AD4C40"
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 7.5), sharex=True, layout="constrained")
    ax1.plot(prices.index, prices, color=blue, lw=1.45)
    ax1.set(title=title, ylabel="Adjusted close (€)")
    ax2.fill_between(prices.index, rolling["drawdown"] * 100, 0, color=red, alpha=.55)
    ax2.set(ylabel="Drawdown (%)")
    for window, color in zip(cfg["rolling_windows"], ["#176C8C", "#784C86", "#9C6236"]):
        ax3.plot(prices.index, rolling[f"annual_vol_{window}d"] * 100, label=f"{window} sessions", lw=1.2, color=color)
    ax3.set(ylabel="Annualized volatility (%)"); ax3.legend(frameon=False, ncol=3)
    fig.savefig(out / "market_price_volatility_drawdown.png", facecolor="white")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.8), layout="constrained")
    for (name, horizon), vals in sampled.items():
        if horizon != 20 or name not in {"moving_block_10d", "ewma_student_t", "flat_latest_ewma_gaussian"}:
            continue
        x = np.sort(vals) * 100
        i = np.arange(0, len(x), max(1, len(x) // 500))
        ax.plot(x[i], (i + 1) / len(x), lw=2, label=name.replace("_", " "))
    ax.axvline(0, lw=.9, color=red)
    ax.set(title=f"{title} · 20-session historical risk benchmarks", xlabel="Simulated cumulative return (%)", ylabel="Cumulative probability")
    ax.legend(frameon=False)
    fig.savefig(out / "market_return_benchmark.png", facecolor="white")
    plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prices", type=Path, required=True)
    parser.add_argument("--prices-metadata", type=Path, required=True)
    parser.add_argument("--benchmark", type=Path)
    parser.add_argument("--benchmark-metadata", type=Path)
    parser.add_argument("--config", type=Path, default=ROOT / "config/simulation_parameters.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    params = json.loads(args.config.read_text(encoding="utf-8"))
    cfg = dict(params["market"], seed=params["seed"])
    cutoff = pd.Timestamp(params["cutoff_date"])
    if bool(args.benchmark) != bool(args.benchmark_metadata):
        parser.error("Supply both the benchmark CSV and its source metadata")
    meta = json.loads(args.prices_metadata.read_text(encoding="utf-8"))
    prices = load_prices(args.prices, meta, cutoff)
    bench = None
    if args.benchmark:
        bench_meta = json.loads(args.benchmark_metadata.read_text(encoding="utf-8"))
        bench = load_prices(args.benchmark, bench_meta, cutoff)
    args.out.mkdir(parents=True, exist_ok=False)
    summary, df = run(prices, bench, cfg, meta, args.out, params["draws"], cutoff)
    files = [args.prices, args.prices_metadata, args.config, Path(__file__)]
    files += [args.benchmark, args.benchmark_metadata] if args.benchmark else []
    report = {"status": "executed", "input_kind": "user_supplied", "prices": meta,
              "through_cutoff": summary["reaches_cutoff"],
              "benchmark": bench_meta if args.benchmark else None,
              "required_cutoff": params["cutoff_date"], "student_t_df": df, "seed": cfg["seed"],
              "sha256": [hashlib.sha256(file.read_bytes()).hexdigest() for file in files]}
    (args.out / "market_data_status.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Executed market risk benchmarks using {len(prices):,} closes through {prices.index[-1].date()}.")


if __name__ == "__main__":
    main()

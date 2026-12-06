#!/bin/sh
# Re-run every analysis and save outputs to ../results. Needs the data collected by the collect_*.py scripts in $KALSHI_DATA (default ../data).
cd "$(dirname "$0")"
R=../results
P="python3 -W ignore"
$P analyze_01_basic_stats.py                          > $R/01_basic_stats.txt
$P analyze_03_calibration_grid.py KXBTC15M live       > $R/03_calibration_grid_btc_recent.txt
$P analyze_03_calibration_grid.py KXGOLD15M live      > $R/03_calibration_grid_gold_recent.txt
$P analyze_03_calibration_grid.py KXBTC15M hist       > $R/03_calibration_grid_btc_older.txt
$P analyze_04_two_sided_limit.py KXBTC15M live,hist   > $R/04_two_sided_limit_btc.txt
$P analyze_04_two_sided_limit.py KXGOLD15M live,hist  > $R/04_two_sided_limit_gold.txt
$P analyze_06_spot_model.py live                      > $R/06_spot_model_btc.txt
$P analyze_07_walk_forward.py KXBTC15M 2026-07-01     > $R/07_walk_forward_btc.txt
$P analyze_07_walk_forward.py KXGOLD15M 2026-10-01    > $R/07_walk_forward_gold.txt
$P analyze_08_monthly.py KXGOLD15M 5 12 0.95 0.99     > $R/08_monthly_gold_rule.txt
$P analyze_08_monthly.py KXBTC15M 5 8 0.95 0.97       > $R/08_monthly_btc_rule.txt
$P analyze_09_hourly_arbitrage.py                     > $R/09_hourly_arbitrage.txt
$P analyze_10_stress_tests.py                         > $R/10_stress_tests.txt
$P analyze_12_other_markets.py                        > $R/12_other_markets.txt
$P analyze_13_portfolio.py                            > $R/13_portfolio_risk.txt
$P analyze_14_baselines.py                            > $R/14_baselines.txt
echo ALL DONE

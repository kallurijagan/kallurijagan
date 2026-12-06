# Kalshi 15-minute BTC & Gold: can a bot make ~$1 every window?

Research done on real Kalshi market data (public API) — not on opinions or vendor claims.
Everything here can be re-run with the scripts in [`scripts/`](scripts/) (see "Reproduce" at the end).
Raw outputs of every test are in [`results/`](results/).

> Not financial advice. Backtests describe the past; the edge found here is small and can disappear.

---

## 1. Short answer

| Question | Answer from the data |
|---|---|
| A **risk-free** way to make $1 per window? | **No.** Three versions were tested (buy YES+NO, resting orders on both sides, 15-min vs hourly market arbitrage). None works after fees. |
| **Buy every window** and make $1? | **No.** At 50¢ the fee (~1.75¢) plus half the spread (~0.5¢) beats any edge. Every "buy every window" variant lost $4–10/day at $1-per-win size. |
| The current `kalshi-btc-paper-bot` (20 UP + 20 DOWN at ≤37¢)? | **Loses money.** About **−$1.02 per window** on BTC (≈ −$71/day, **−$25,651 over the last 360 days**) and −$0.96 per window on gold. Do not run it with real money. |
| Is there **any** edge? | **Yes, a small one:** contracts priced **95–99¢ in the middle of the window win slightly more often than their price says** (classic favourite–longshot bias). After fees it is about **+0.5 to +1¢ per contract**. It held up on data it was not fitted to, in gold, BTC (one rule), ETH, SOL and silver. |
| Can that reach **$1 per window**? | **On average, roughly yes — with real risk.** Gold + BTC sized at **$4 net per win** averaged **≈ $1.07 per traded window** (≈ $43/day) in the backtest. "$1 per 15-minute slot" needs the same rule on 5 markets at $3 per win. If the edge is only half as big, profits fall by more than half and drawdowns get serious (tables in §6). |

---

## 2. The markets (facts from Kalshi's API)

| | BTC — `KXBTC15M` | Gold — `KXGOLD15M` |
|---|---|---|
| Question | "BTC price up in next 15 mins?" | "Gold price up in next 15 mins?" |
| YES (UP) wins if | average of 60 s of CF Benchmarks BRTI before close ≥ same average before open | Pyth gold 1-min close at the end ≥ close at the start |
| Trading hours | 24/7, 96 windows/day | weekdays, ~88 windows/day |
| Fee (API `fee_type`) | `quadratic`, multiplier 1 → taker fee = round-up(0.07 × C × P × (1−P)) | same |
| Liquidity | median ~650k contracts per window over the year (3.5M recently); spread usually 1¢, 0.1¢ near 0/100 | median ~290k contracts per window; spread 1¢ |
| Price grid | 0.1¢ steps below 10¢ and above 90¢, 1¢ steps between | same |
| Data used | 33,605 windows, 11 Dec 2025 → 6 Dec 2026 | 8,400 windows, 31 Jul → 4 Dec 2026 |
| UP won | 49.6% | 49.2% |

Also used: Coinbase BTC-USD 1-minute prices for the whole year (520k minutes), Kalshi hourly BTC markets (`KXBTCD`) for 1,602 hours, and ETH / SOL / silver 15-minute markets (Oct 7 → Dec 6) as an extra check.

**Fees and rewards** (checked through web search of Kalshi's own pages; the pages could not be opened
directly from the research environment): Kalshi's fee schedule lists most markets as **taker fees only**, with the
maker multiplier at 0 unless a market sets one. The API reports `quadratic` for both series (series with maker fees
show `quadratic_with_maker_fees`), and neither series has ever had a fee change, so resting (maker) orders here very
likely pay nothing. The favourite rule takes the ask, so it pays the normal taker fee either way. Check your first
real fills against the formula.

Kalshi also runs two liquidity programs. The **Liquidity Incentive Program** is open to most regular US members and
pays $1–$1,000 per market per day, split by each member's share of qualifying resting orders (which markets qualify
changes; check the help page). The **Designated Liquidity Provider program** lists "Crypto 15min" markets, but needs
a Market Maker Agreement with Kalshi and is listed as ending 31 Dec 2026. Both pay for resting two-sided quotes,
which lose money to adverse selection on their own (§4), so neither is a risk-free plan for a small bot.

---

## 3. How the test works

For every window and every minute, the minute-close **best bid and ask** were taken from Kalshi's
1-minute candles. A "buy" pays the **ask at that moment** plus the **taker fee** (rounded up per order),
and is held to Kalshi's official result. A strategy only uses information available at that moment.
Rules were chosen on older data and then checked on newer data they had never seen.

---

## 4. What does NOT work (and why)

1. **Prices are accurate.** Across ~665,000 minute snapshots (BTC and gold, minutes 5–12), the price is almost exactly the win rate
   (results/03 and /14). Buying at any price from 5¢ to 95¢ loses **0.3–2.7¢ per contract after fees**.
2. **Buy every window** (always UP, always DOWN, or the side leading at minute 1), sized so a win nets $1:
   BTC **−$7 to −$10/day**, gold **−$4 to −$8/day** (results/14).
3. **Martingale (double after losses)** cannot fix a negative edge; it only converts many small wins into a
   rare loss big enough to wipe the account.
4. **Resting limit orders on both sides** (the paper bot's idea, any price 10–45¢): loses even with zero fees,
   because a resting order only fills when the price is moving through it (adverse selection)
   (results/04). The 37¢/20-contract version: −$1.02 per window on BTC over the full year.
5. **A faster / smarter fair-value model** (Coinbase price vs target, realized volatility): Kalshi's own price
   predicts outcomes better at every minute; trading their disagreements loses (results/06). What is left of a
   speed edge is sub-second and belongs to professional firms.
6. **15-min vs hourly arbitrage** (same settlement number at the top of each hour): in 1,602 hours the prices
   were inconsistent by more than both fees in only **20 minute-snapshots (16 windows)**, usually < 1¢ per $1
   (results/09). Not a business.

---

## 5. What DOES work a little: the favourite rule

**The edge.** People overpay for lottery-ticket longshots (1–5¢ contracts lose 1.1–1.6¢ each in all five
markets), so the near-certain side is slightly cheap. Pooled over minutes 5–12, buying at 95–99¢ returned
**+0.2¢ (BTC)** and **+0.45¢ (gold)** per contract after fees over the whole period; the best timing windows below
do better.

### Exact rules

Check at exactly **5:00, 6:00, 7:00 … minutes after the window opens** (the backtest decision points).
"Favourite" = the side whose price is above 50¢ (YES if `yes_ask ≥ 1 − yes_bid`, else NO).

| | Gold `KXGOLD15M` | BTC `KXBTC15M` |
|---|---|---|
| Check minutes | 5, 6, … 12 | 5, 6, 7, 8 |
| Buy the favourite if its **ask** is | 95¢ – 99¢ | 95¢ – 97¢ |
| Also require | spread (yes_ask − yes_bid) ≤ 3¢ | same |
| Trades per window | at most 1 (first minute that qualifies), hold to settlement, no stop-loss | same |
| Order | limit buy **at the current ask** (immediate-or-cancel), never above it | same |
| Size | `N = ceil(W / (1 − ask − 0.07·ask·(1−ask)))` where **W = net $ you want per win** | same |

Example: ask 96¢, W = $4 → N = ceil(4 / 0.03731) = 108 contracts, cost ≈ $103.7, win ≈ +$4, loss ≈ −$104.

### Results at W = $1 per win

| | Gold rule | BTC rule |
|---|---|---|
| Fitted on → tested on | Aug–Sep → **Oct–Dec** | Dec–Jun → **Jul–Dec** |
| Edge on fitting data | +0.66¢/contract (t = 1.8) | +0.85¢ (t = 2.4) |
| Edge on unseen data | **+0.85¢ (t = 2.6)** | **+1.04¢ (t = 2.5)** |
| All data | 3,897 trades, win 97.5%, +0.76¢/contract | 3,951 trades, win 97.1%, +0.93¢/contract |
| Trades in % of windows | ~47% | ~12% |
| Months positive | 4 of 4 full months | 10 of 13 (2 partial) |
| Profit | $922 in ~4 months ($0.11/window) | $923 in 12 months ($0.03/window) |
| With 0.3¢ worse fills | +0.48¢/contract | +0.65¢/contract |

Checks (results/10, /12): a stop-loss **reduces** profit (prices jump through it); resting (maker) orders
instead of taking the ask fill ~74% of the time and earn **less**; the same rule, untuned, was positive on
ETH (+0.31¢), SOL (+0.52¢) and silver (+0.54¢). Late entries (minutes 12–14) are **not** profitable on BTC.

---

## 6. Sizing to the $1 goal

Gold + BTC rules together, Aug 1 – Dec 5 2026; 30-day results from 4,000 bootstrap re-shuffles of real days.
"Edge halved" subtracts half of the measured edge from every trade — a realistic "what if it is weaker" case.

| Net per win (W) | Backtest $/day | Avg per traded window | 30-day median | 30-day worst 5% | Chance of a −50% drawdown (bank $500 / $1,000 / $2,000) |
|---|---|---|---|---|---|
| $1 | $10.8 | $0.27 | +$343 | +$72 | 0.1% / 0.0% / 0.0% |
| $2 | $21.6 | $0.54 | +$688 | +$142 | 2.5% / 0.0% / 0.0% |
| $4 | **$43.3** | **$1.07** | +$1,390 | +$320 | 15.6% / 2.1% / 0.0% |
| $4, **edge halved** | $18.9 | $0.47 | +$630 | **≈ −$420** | 34% / 13.5% / 1.3% |

Five markets (gold + BTC + ETH + SOL + silver, Oct 7 – Dec 5, only 2 months of data):

| W | Backtest $/day | Per 15-min slot | Chance of −50% drawdown, bank $2,000 | Edge halved: $/day, drawdown chance |
|---|---|---|---|---|
| $1 | $33 | $0.35 | 0.0% | $13, 0.0% |
| $3 | **$100** | **≈ $1.04** | 0.2% | $38, 6.8% |

What a loss looks like: at W = $4 a single losing gold trade costs ~$120; the worst backtest day at W = $1 was
−$86 (so ≈ −$340 at W = $4). Losses cluster on volatile days.

---

## 7. Risks to take seriously

- **The edge is thin.** At the gold rule's average price (96.4¢) the break-even win rate is ~96.6% (price + fee); the rule won ~97.5%. One extra loss per
  100 trades erases it. It could shrink as more bots buy favourites, or if Kalshi changes fees.
- **Short history for gold** (4 months) and the extra markets (2 months).
- **Fees could change.** The taker fee is the main cost; a higher taker fee would erase the edge. Fee details were
  confirmed only through search summaries of Kalshi's pages (see §2).
- **Correlated losses**: BTC/ETH/SOL crash together; gold/silver move together.
- **Operational**: server clock (use NTP), API errors, partial fills, Kalshi outages. Kalshi needs the full stake
  as collateral (peak ≈ $250 at W = $4 with gold + BTC).
- **This repository is public** — anyone can read this strategy.

---

## 8. What to do, step by step

1. **Stop** any plan to run the 37¢ two-sided bot with real money.
2. **Forward paper-test the favourite rule for 3–4 weeks** (no money): log the ask you would have paid, the
   fill depth, and the result. Target ≥ 1,000 gold + BTC signals. It is only confirmed if the paper win rate is
   above the break-even rate by ~0.5 points (≈ +0.4¢/contract or better).
3. **Go live small: W = $1** (≈ $30 per trade) with ≥ $500 set aside. Expect ≈ $5–11/day if the edge holds.
4. **Scale only on evidence**: after ~1,000 live trades with ≥ +0.4¢/contract, move to W = $2, then $4
   (≈ $1 per traded window) — and only with ≥ $2,000 behind it.
5. **Hard limits in the bot**: one position per market per window; stop for the day if the day's loss passes 3 × W × $30 (about the worst backtest day);
   kill switch if the rolling 500-trade edge turns negative; optional skip of windows that contain scheduled
   US data releases (8:30 / 10:00 ET).
6. Optional: add ETH, SOL, silver with the minutes 8–11, 97–99¢ version only after they pass their own paper test.

---

## 9. Reproduce

```bash
cd kalshi-15min-research/data
python3 ../scripts/collect_markets.py KXBTC15M KXGOLD15M      # settled markets (live + historical endpoints)
touch candles_KXBTC15M.csv candles_KXGOLD15M.csv
python3 ../scripts/collect_candles.py KXGOLD15M                # 1-min candles, markets since the history cut-off
python3 ../scripts/collect_candles.py KXBTC15M
python3 ../scripts/collect_hist_candles.py KXGOLD15M           # older markets (slow: ~0.4 s each; add "W NW" args to split)
python3 ../scripts/collect_hist_candles.py KXBTC15M
python3 ../scripts/collect_coinbase.py                         # Coinbase BTC-USD 1-min
python3 ../scripts/collect_hourly_pairs.py && python3 ../scripts/collect_hourly_candles.py
python3 ../scripts/collect_live_only.py KXETH15M KXSOL15M KXSILVER15M   # then collect_candles.py for each
sh ../scripts/run_all_analyses.sh                              # writes ../results/*.txt
```

Needs Python 3 with `pandas`, `numpy`, `requests`. Only public, unauthenticated GET endpoints are used.

---

## Sources

- Kalshi public API (`api.elections.kalshi.com/trade-api/v2`): markets, 1-minute candles, series fee type, settlement rules.
- Coinbase Exchange public API: BTC-USD 1-minute candles.
- [Kalshi fee schedule](https://kalshi.com/fee-schedule) · [fee schedule PDF](https://kalshi.com/docs/kalshi-fee-schedule.pdf) · [Kalshi help: Fees](https://help.kalshi.com/en/articles/13823805-fees)
- [Kalshi help: Liquidity Incentive Program](https://help.kalshi.com/en/articles/13823851-liquidity-incentive-program) · [Kalshi help: Liquidity Provider Program](https://help.kalshi.com/en/articles/15410219-liquidity-provider-program)

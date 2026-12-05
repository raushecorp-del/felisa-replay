# FELISA Replay | Solana risk lab

A standalone, read-only demonstrator: audit one historical entry rule on
three Solana pools. Compare the same baseline with a deterministically guarded
version, inspect vetoes, and see gross results, estimated costs and net
results. A stricter 0.1% participation scenario is an illustrative stress
test, not a calibrated recommendation. No private FELISA or RAUSHE Creator
code, wallet, order submission, leverage or real funds.

## Run

Python 3.10+ and internet access, no Python dependencies. Use the CoinGecko
Analyst key shared privately by the hackathon. Do not paste it in chat or commit
it. This workspace has no access to your key unless you set it locally.

PowerShell (hidden input; temporary process environment):
```powershell
$env:COINGECKO_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'CoinGecko key' -AsSecureString)).Password
python replay.py --source coingecko
Remove-Item Env:COINGECKO_API_KEY
```

Bash:
```bash
read -rs -p 'CoinGecko key: ' COINGECKO_API_KEY; echo
export COINGECKO_API_KEY
python3 replay.py --source coingecko
unset COINGECKO_API_KEY
```

Open `build/index.html` in your browser. `build/report.json` contains the
auditable decisions. Use `python replay.py --offline` to recreate both outputs
from the local cached candles without another request. `--source
coingecko-demo` is available for a Demo key if its plan supports pool OHLCV.
`--source geckoterminal` is an anonymous development fallback, clearly
labelled in outputs; use actual CoinGecko API output for submission.
Run tests with `python -m unittest -v`.

## How CoinGecko API is used

The default path queries CoinGecko Pro API's on-chain hourly pool OHLCV:
`GET /api/v3/onchain/networks/solana/pools/{address}/ohlcv/hour`.
Prices and hour volumes drive every entry signal, fill, cost estimate and
liquidity veto. The cutoff is fixed to 2026-12-05 20:00 UTC for reproducible
runs; pass `--end` with an elapsed, timezone-aware hour to change it.
The dashboard credits the actual source. Raw candles and generated outputs
are local, ignored by Git and not meant to be distributed in the public repo.

## How Solana is used

Data comes from three real Solana pools, including two SOL/USDC venues and
a thinner/newer QI/SOL example. Pool addresses are displayed and fixed for
reproducibility. They are illustrative, not representative, and this choice
does not eliminate selection or survivorship bias. Evaluation coverage is
displayed for each pool, since a new pool may not cover all 72 hours.

## Method

The evaluation is the last 72 closed hours; earlier data provides warmup
for a fixed, untuned 12-bar breakout rule. Entries are next-bar opens;
exits are opens six hours later. Do not assume perfect ordering of events
inside a candle. Missing stretches are excluded from signals/fills. There
is one simulated position per pool, $200 starting funds and at most $100
per order including entry costs. Each side pays an illustrative 30 bps fee
and a slippage estimate based on participation in mean traded USD volume
over the six hours known when the signal is observed. No current/future
reserves are used, and this model cannot infer actual historical depth or
execution. Baseline uses the same cost model without the participation veto.
No tuning, outperformance claim or recommendation is implied.

## New build for the hackathon

The market replay, deterministic guard, baseline comparison, audit log
and dashboard were created as a standalone entry on 5 December 2026.
Nothing from the original private implementations is included.

## Official CoinGecko replay

The two SOL/USDC pools each supplied 72 evaluation hours. QI/SOL supplied 42. On QI/SOL the baseline and standard guard each simulated one fill, with $29.71 gross and $1.17 estimated costs. The 0.1% stress cap rejected three entry signals and simulated zero fills. Results describe this historical sample only.

![Replay overview](docs/images/overview.png)
![QI/SOL standard guard](docs/images/costs.png)
![QI/SOL stress decisions](docs/images/vetoes.png)

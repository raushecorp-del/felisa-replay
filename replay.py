"""Reproducible, offline-first Solana OHLCV replay. No transaction code."""
import argparse
import datetime as dt
import json
import math
import os
import pathlib
import time
import urllib.parse
import urllib.request
from urllib.error import HTTPError

POOLS = {
    "Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE": "SOL / USDC · A",
    "DJNtGuBGEQiUCWE8F981M2C3ZghZt2XLD8f2sQdZ6rsZ": "SOL / USDC · B",
    "BW6QDjTJVoAZ54niFH7Wr7fcKBWcx6VHpmESXJ8FguUp": "QI / SOL",
}
SOURCES = {
    "coingecko": ("https://pro-api.coingecko.com/api/v3/onchain", "x-cg-pro-api-key"),
    "coingecko-demo": ("https://api.coingecko.com/api/v3/onchain", "x-cg-demo-api-key"),
    "geckoterminal": ("https://api.geckoterminal.com/api/v2", ""),
}
WINDOW, HOLD, STEP = 12, 6, 3600
END = "2026-12-05T20:00:00+00:00"
FEE_BPS, BASE_SLIP_BPS = 30, 10
NOTIONAL, STARTING = 100.0, 200.0
MAX_PARTICIPATION, MAX_SLIPPAGE_BPS = 0.01, 50.0
ROOT = pathlib.Path(__file__).resolve().parent

def parse(rows, cutoff):
    result = {}
    for raw in rows:
        t, o, h, l, c, v = map(float, raw)
        if not all(map(math.isfinite, (t,o,h,l,c,v))) or t != int(t) or t % STEP or not (0 < l <= min(o,c) <= max(o,c) <= h) or v < 0:
            raise ValueError("Invalid OHLCV row")
        if t < cutoff:
            row = (int(t),o,h,l,c,v)
            if t in result and result[t] != row:
                raise ValueError("Conflicting candles at the same timestamp")
            result[t] = row
    return sorted(result.values())

def fetch(source, cutoff, limit=240):
    url, auth = SOURCES[source]
    secret = os.environ.get("COINGECKO_API_KEY","")
    if auth and not secret:
        raise ValueError("Set COINGECKO_API_KEY in your environment; see README.")
    headers = {"Accept":"application/json","User-Agent":"FELISA-Replay/1.0"}
    if auth:
        headers[auth] = secret
    pools = {}
    qs = urllib.parse.urlencode(dict(limit=limit,before_timestamp=cutoff,currency="usd",token="base"))
    for j,address in enumerate(POOLS):
        if j: time.sleep(1.05)
        for attempt in range(3):
            try:
                request = urllib.request.Request(f"{url}/networks/solana/pools/{address}/ohlcv/hour?{qs}",headers=headers)
                with urllib.request.urlopen(request,timeout=22) as response:
                    doc = json.load(response)
                break
            except HTTPError as exc:
                if exc.code not in (429, 502, 503) or attempt == 2:
                    raise RuntimeError(f"{source}: HTTP {exc.code} for pool {address}") from None
                time.sleep(2**(attempt+1))
        pools[address] = parse(doc["data"]["attributes"]["ohlcv_list"],cutoff)
    return dict(provider=source, cutoff=cutoff, fetched_at=dt.datetime.now(dt.timezone.utc).isoformat(), pools=pools)

def replay(rows, evaluation_start, guarded, participation_cap=MAX_PARTICIPATION):
    trades, vetoes = [], []
    equity = STARTING
    i = WINDOW
    # Rule uses the signal hour close. Fill uses only the next hourly open.
    while i + 1 + HOLD < len(rows):
        if rows[i][0] < evaluation_start:
            i += 1
            continue
        signal = rows[i]
        window = rows[i-WINDOW:i]
        if any(b[0]-a[0]!=STEP for a,b in zip(window, window[1:]+[signal])):
            i += 1
            continue
        if signal[4] <= max(r[2] for r in window):
            i += 1
            continue
        volume = sum(r[5] for r in rows[i-5:i+1])/6
        size = min(NOTIONAL, max(0, equity))
        if not size:
            break
        participation = size/volume if volume else None
        # A disclosed illustrative cost model, not historical order-book depth.
        slip = BASE_SLIP_BPS + 2000*min(participation if participation is not None else 1,1)
        event = dict(signal=signal[0], average_hourly_volume=round(volume,2),
                     participation=participation, assumed_slippage_bps=round(slip,2))
        if guarded and (participation is None or participation > participation_cap or slip>MAX_SLIPPAGE_BPS):
            vetoes.append(dict(event, reason="LOW_VOLUME" if participation is None or participation>participation_cap else "SLIPPAGE_CAP"))
            i += 1
            continue
        segment = rows[i:i+HOLD+2]
        if any(b[0]-a[0]!=STEP for a,b in zip(segment,segment[1:])):
            vetoes.append(dict(event, reason="MISSING_BARS"))
            i += 1
            continue
        entry, exit_ = segment[1], segment[-1]
        rate=(FEE_BPS+slip)/10000
        # Size includes entry costs. Exit costs are charged on exit proceeds.
        gross = size * (exit_[1]/entry[1]-1)
        net = size * (exit_[1]/entry[1] * (1-rate)/(1+rate) - 1)
        equity += net
        trades.append(dict(event, entry=entry[0], exit=exit_[0], entry_open=entry[1], exit_open=exit_[1],
                           gross=gross, net=net, costs=gross-net, equity=equity))
        i += HOLD+1
    return dict(trades=trades,vetoes=vetoes,gross=sum(x["gross"] for x in trades),
                net=equity-STARTING,costs=sum(x["costs"] for x in trades))

def report(data):
    ordered={p:parse(rows,data["cutoff"]) for p,rows in data["pools"].items()}
    if not ordered or any(len(rows)<WINDOW+HOLD+2 for rows in ordered.values()):
        raise ValueError("Need at least 20 hourly candles in each pool")
    # Same fixed chronological holdout for every pool. No parameter tuning.
    split=data["cutoff"]-72*STEP
    return dict(provider=data["provider"],fetched_at=data["fetched_at"], cutoff=data["cutoff"], evaluation_start=split,
                assumptions=dict(fee_bps=FEE_BPS,base_slip_bps=BASE_SLIP_BPS,cap_bps=MAX_SLIPPAGE_BPS,
                                 start=STARTING, notional=NOTIONAL,cap_participation=MAX_PARTICIPATION,
                                 lookback=WINDOW,hold=HOLD),
                pools=[dict(address=p, label=POOLS.get(p,p),candles=len(rows), observed_eval=sum(row[0]>=split for row in rows),
                            exposed=replay(rows,split,False),audit=replay(rows,split,True), stress=replay(rows,split,True,0.001))
                       for p,rows in ordered.items()])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",choices=SOURCES, default="coingecko")
    parser.add_argument("--end",default=END)
    parser.add_argument("--cache",type=pathlib.Path,default=ROOT/"build"/"candles.json")
    parser.add_argument("--offline",action="store_true")
    parser.add_argument("--out",type=pathlib.Path,default=ROOT/"build")
    args=parser.parse_args()
    end=dt.datetime.fromisoformat(args.end)
    if end.utcoffset() is None or end.timestamp()%STEP or end.timestamp()>time.time():
        parser.error("--end must be an elapsed full hour with explicit timezone")
    if args.offline:
        data=json.loads(args.cache.read_text(encoding="utf-8"))
    else:
        data=fetch(args.source,int(end.timestamp()))
        args.cache.parent.mkdir(parents=True,exist_ok=True)
        args.cache.write_text(json.dumps(data),encoding="utf-8")
    result=report(data)
    args.out.mkdir(parents=True,exist_ok=True)
    js=json.dumps(result,allow_nan=False).replace("<","\\u003c")
    (args.out/"report.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    (args.out/"index.html").write_text((ROOT/"dashboard.html").read_text(encoding="utf-8").replace("__REPORT__",js),encoding="utf-8")
    for p in result["pools"]:
        print(f'{p["label"]:20} raw {p["exposed"]["net"]:+.2f} guard {p["audit"]["net"]:+.2f} '
              f'trades {len(p["audit"]["trades"])} vetoes {len(p["audit"]["vetoes"])}')

if __name__=="__main__":
    try: main()
    except (ValueError,RuntimeError,OSError) as exc: raise SystemExit(str(exc))

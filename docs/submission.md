# FELISA Replay | Solana risk lab

FELISA Replay lets a builder inspect how estimated execution costs and a participation limit affect a historical breakout strategy. It uses hourly OHLCV from the CoinGecko on-chain API for three Solana pools. The baseline and guarded strategies see the same candles and use the same fee and slippage assumptions. Each rejected entry includes its reason.

In the QI/SOL sample the standard guard allowed one simulated trade. Tightening the cap to 0.1% rejected three entry signals. This is a historical simulation with partial coverage on this pool. It places no orders and makes no claim about future returns.

The standalone replay, comparison, audit log and dashboard were built for this hackathon. Reproduction instructions and screenshots are included in the repository.

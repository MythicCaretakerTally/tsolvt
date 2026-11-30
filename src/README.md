# GEX BTC

The package uses UTC and keeps OI, GEX, and levels semantically separate.
Deribit supplies crypto options (BTC, ETH and other discovered currencies);
Alpaca supplies the US-market assets exposed by the registry (SPX, NASDAQ
through the documented QQQ proxy, and direct SPY/IWM/TLT/GLD/IBIT/stock
underlyings). OKX, Binance and Bybit are not queried.

Alpaca credentials are read only from `ALPACA_API_KEY`/
`ALPACA_SECRET_KEY` or the ignored `.env.local` file. They are never printed.

Start the local monitor with:

```bash
python run_monitor.py
```

Abra a URL exibida no terminal. Se a porta 8000 estiver ocupada, o launcher
seleciona automaticamente a próxima porta livre.

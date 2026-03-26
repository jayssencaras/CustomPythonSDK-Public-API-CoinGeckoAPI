# geckopy

Async-first Python SDK for the CoinGecko public API.

![CI](https://github.com/geckopy/geckopy/actions/workflows/ci.yml/badge.svg)
[![Coverage](https://codecov.io/gh/geckopy/geckopy/branch/main/graph/badge.svg)](https://codecov.io/gh/geckopy/geckopy)
![PyPI](https://img.shields.io/pypi/v/geckopy.svg)

## Installation

### With pip

```bash
pip install geckopy
```

### With Poetry

```bash
poetry add geckopy
```

Optional DataFrame support:

```bash
poetry add geckopy --extras "pandas"
```

## Quick Start

### Sync

```python
from geckopy import GeckoClient

with GeckoClient(api_key="YOUR_KEY") as client:
    coin = client.coins.get("bitcoin")
    print(coin.name, coin.market_data.current_price["usd"])

    prices = client.simple.price(["bitcoin", "ethereum"], vs_currencies=["usd", "eur"])
    print(prices.root["bitcoin"].root["usd"])
```

### Async

```python
import asyncio
from geckopy import AsyncGeckoClient


async def main() -> None:
    async with AsyncGeckoClient(api_key="YOUR_KEY") as client:
        markets = await client.markets.list(vs_currency="usd", per_page=50)
        for m in markets:
            print(m.symbol, m.current_price)

        prices = await client.simple.price(["bitcoin", "ethereum"], vs_currencies=["usd", "eur"])
        print(prices.root["ethereum"].root["eur"])


asyncio.run(main())
```

## API Reference

| SDK call | Upstream endpoint |
|---|---|
| `client.ping.check()` | `GET /ping` |
| `client.coins.list()` | `GET /coins/list` |
| `client.coins.list_all()` | helper for `/coins/list` chunking |
| `client.coins.get(id)` | `GET /coins/{id}` |
| `client.markets.list(...)` | `GET /coins/markets` |
| `client.markets.list_all(...)` | pagination helper for `/coins/markets` |
| `client.coins.ohlc.get_range(...)` | `GET /coins/{id}/ohlc/range` |
| `client.simple.price(...)` | `GET /simple/price` |

## Contributing

1. Fork the repository.
2. Create a feature branch.
3. Run `pytest --cov` and ensure coverage stays above 90%.
4. Submit a pull request.


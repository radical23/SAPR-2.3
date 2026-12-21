from fastapi import FastAPI, Query, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import requests
import os

app = FastAPI(title="CoinGecko Crypto Explorer API")

COINGECKO_API = "https://api.coingecko.com/api/v3/coins/markets"
TIMEOUT = 10

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
if os.path.isdir(ASSETS_DIR):
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")


@app.get("/index")
def get_index():
    index_path = os.path.join(ASSETS_DIR, "index.html")
    if not os.path.isfile(index_path):
        raise HTTPException(status_code=404, detail="index.html не найден")
    return FileResponse(index_path, media_type="text/html")

@app.get("/api/crypto")
def get_crypto_market(
    vs_currency: str = Query("usd", description="Валюта котировки: usd, eur, rub"),
    min_market_cap: float = Query(0, ge=0, description="Минимальная рыночная капитализация"),
    order: str = Query("market_cap_desc", description="Сортировка: market_cap_desc, volume_desc, market_cap_asc"),
    page: int = Query(1, ge=1, description="Номер страницы"),
    per_page: int = Query(10, ge=1, le=250, description="Записей на странице (макс. 250)")
):
    # Валидация валюты
    allowed_currencies = {"usd", "eur", "rub", "gbp", "jpy"}
    if vs_currency.lower() not in allowed_currencies:
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемая валюта. Допустимые: {', '.join(allowed_currencies)}"
        )

    # Валидация сортировки
    allowed_orders = {"market_cap_desc", "market_cap_asc", "volume_desc", "volume_asc"}
    if order not in allowed_orders:
        raise HTTPException(
            status_code=400,
            detail=f"Неверная сортировка. Допустимые: {', '.join(allowed_orders)}"
        )

    try:
        data = fetch_crypto(vs_currency.lower(), order, page, per_page)
        return build_report(data, min_market_cap, page, per_page, vs_currency.lower())

    except requests.Timeout:
        raise HTTPException(
            status_code=504,
            detail="Внешний сервис CoinGecko не ответил вовремя (тайм-аут)"
        )

    except requests.HTTPError as e:
        if e.response.status_code == 429:
            raise HTTPException(
                status_code=503,
                detail="Превышен лимит запросов к CoinGecko. Попробуйте позже."
            )
        raise HTTPException(
            status_code=502,
            detail=f"Ошибка внешнего сервиса: {e.response.status_code}"
        )

    except requests.RequestException as e:
        raise HTTPException(
            status_code=502,
            detail=f"Не удалось подключиться к CoinGecko API: {str(e)}"
        )


def fetch_crypto(vs_currency, order, page, per_page):
    params = {
        "vs_currency": vs_currency,
        "order": order,
        "page": page,
        "per_page": per_page,
        "price_change_percentage": "24h"
    }
    resp = requests.get(COINGECKO_API, params=params, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def build_report(data, min_market_cap, page, per_page, vs_currency):
    # Фильтрация по минимальной капитализации
    filtered = [c for c in data if (c.get("market_cap") or 0) >= min_market_cap]

    # Самая дорогая монета
    top_coin = None
    if filtered:
        top = filtered[0]
        top_coin = {
            "name": top["name"],
            "symbol": top["symbol"].upper(),
            "price": top["current_price"],
            "market_cap": top["market_cap"]
        }

    coins = []
    for c in filtered:
        coins.append({
            "name": c["name"],
            "symbol": c["symbol"].upper(),
            "price": c["current_price"],
            "market_cap": c.get("market_cap"),
            "volume_24h": c.get("total_volume"),
            "change_24h_percent": c.get("price_change_percentage_24h"),
            "rank": c.get("market_cap_rank")
        })

    return {
        "total_count": len(filtered),
        "top_coin": top_coin,
        "coins": coins,
        "page": page,
        "per_page": per_page,
        "vs_currency": vs_currency
    }
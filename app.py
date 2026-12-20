from flask import Flask, render_template, request, jsonify
import requests
import time

app = Flask(__name__)

API_URL = "https://api.coingecko.com/api/v3/simple/price"

AVAILABLE_COINS = {
    "bitcoin": "Bitcoin (BTC)",
    "ethereum": "Ethereum (ETH)",
    "solana": "Solana (SOL)",
    "dogecoin": "Dogecoin (DOGE)",
    "toncoin": "Toncoin (TON)",
    "ripple": "Ripple (XRP)",
    "cardano": "Cardano (ADA)",
    "litecoin": "Litecoin (LTC)",
}

AVAILABLE_CURRENCIES = ["usd", "eur", "rub", "gbp"]

_cache = {}
CACHE_TTL = 300


def get_rates(ids, vs):
    key = f"{','.join(ids)}|{vs}"
    now = time.time()

    if key in _cache and now - _cache[key][0] < CACHE_TTL:
        return _cache[key][1], True

    resp = requests.get(
        API_URL,
        params={"ids": ",".join(ids), "vs_currencies": vs},
        timeout=10,
    )
    resp.raise_for_status()
    raw = resp.json()

    result = []
    for coin_id in ids:
        if coin_id in raw and vs in raw[coin_id]:
            result.append({
                "id": coin_id,
                "price": raw[coin_id][vs],
                "currency": vs,
            })

    _cache[key] = (now, result)
    return result, False


@app.route("/")
def index():
    return render_template(
        "index.html",
        coins=AVAILABLE_COINS,
        currencies=AVAILABLE_CURRENCIES,
    )


@app.route("/crypto")
def crypto():
    ids_param = request.args.get("ids", "").strip()
    vs = request.args.get("vs", "usd").strip().lower()

    if not ids_param:
        return jsonify({"error": "Параметр ids обязателен."}), 400

    ids = [x.strip().lower() for x in ids_param.split(",") if x.strip()]

    if vs not in AVAILABLE_CURRENCIES:
        return jsonify({
            "error": f"Неизвестная валюта: {vs}.",
            "available_currencies": AVAILABLE_CURRENCIES,
        }), 400

    unknown = [c for c in ids if c not in AVAILABLE_COINS]
    if unknown:
        return jsonify({
            "error": f"Неизвестный идентификатор монеты: {', '.join(unknown)}.",
            "available": list(AVAILABLE_COINS.keys()),
        }), 400

    try:
        rates, cached = get_rates(ids, vs)
    except requests.RequestException:
        return jsonify({"error": "Внешний API недоступен."}), 502

    return jsonify({"rates": rates, "cached": cached})


if __name__ == "__main__":
    app.run(debug=True)
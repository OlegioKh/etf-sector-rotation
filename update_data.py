"""
Оновлює дані для дашборду «Куди йдуть гроші».

Завантажує тижневі ціни 28 секторних ETF з Yahoo Finance (через yfinance),
рахує тижневу зміну ціни і зберігає все в data/data.json, який читає index.html.

Запуск:
    pip install -r requirements.txt
    python update_data.py

Без інтернету можна зібрати дані з готового CSV (ticker,date,adjclose):
    python update_data.py --from-csv prices.csv
"""

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

START = "2015-12-21"          # перший понеділок перед 2016 роком
FIRST_SEASON_YEAR = 2016

# тикер, назва (укр), група (укр), назва (англ), група (англ) — порядок тут = порядок рядків на сайті
ETFS = [
    ("SPY", "S&P 500", "Ринок", "S&P 500", "Market"),
    ("QQQ", "Nasdaq-100", "Ринок", "Nasdaq-100", "Market"),
    ("IWM", "Малі компанії (Russell 2000)", "Ринок", "Small caps (Russell 2000)", "Market"),
    ("XLK", "Технології", "Технології", "Technology", "Technology"),
    ("SMH", "Напівпровідники", "Технології", "Semiconductors", "Technology"),
    ("IGV", "Програмне забезпечення", "Технології", "Software", "Technology"),
    ("ARKK", "Інноваційні компанії", "Технології", "Innovation", "Technology"),
    ("XLF", "Фінанси", "Фінанси", "Financials", "Financials"),
    ("KRE", "Регіональні банки", "Фінанси", "Regional banks", "Financials"),
    ("XLE", "Енергетика", "Сировина", "Energy", "Commodities"),
    ("XLB", "Матеріали", "Сировина", "Materials", "Commodities"),
    ("XLI", "Промисловість", "Промисловість", "Industrials", "Industrials"),
    ("ITA", "Оборона й аерокосміка", "Промисловість", "Aerospace & defense", "Industrials"),
    ("JETS", "Авіакомпанії", "Промисловість", "Airlines", "Industrials"),
    ("XLY", "Споживчі товари (циклічні)", "Споживчий сектор", "Consumer discretionary", "Consumer"),
    ("ITB", "Забудовники", "Споживчий сектор", "Homebuilders", "Consumer"),
    ("XLC", "Комунікації", "Споживчий сектор", "Communication services", "Consumer"),
    ("XLP", "Товари першої необхідності", "Захисні", "Consumer staples", "Defensive"),
    ("XLU", "Утиліти", "Захисні", "Utilities", "Defensive"),
    ("XLV", "Охорона здоров'я", "Захисні", "Health care", "Defensive"),
    ("XBI", "Біотехнології", "Захисні", "Biotech", "Defensive"),
    ("XLRE", "Нерухомість", "Захисні", "Real estate", "Defensive"),
    ("GLD", "Золото", "Альтернативи", "Gold", "Alternatives"),
    ("GDX", "Золотодобувачі", "Альтернативи", "Gold miners", "Alternatives"),
    ("TLT", "Довгі облігації США", "Альтернативи", "Long-term US Treasuries", "Alternatives"),
    ("IBIT", "Bitcoin", "Альтернативи", "Bitcoin", "Alternatives"),
    ("KWEB", "Інтернет Китаю", "Міжнародні", "China internet", "International"),
    ("EEM", "Ринки, що розвиваються", "Міжнародні", "Emerging markets", "International"),
]

OUT = Path(__file__).parent / "data" / "data.json"


def load_from_yahoo() -> dict:
    """Повертає {тикер: pd.Series скоригованих тижневих цін, індекс = понеділок тижня}."""
    import yfinance as yf

    tickers = [e[0] for e in ETFS]
    df = yf.download(
        tickers,
        start=START,
        interval="1wk",
        auto_adjust=True,      # ціни з урахуванням дивідендів і спліт
        progress=False,
        group_by="ticker",
        threads=True,
    )
    prices = {}
    for t in tickers:
        try:
            s = df[t]["Close"].dropna()
        except KeyError:
            print(f"  ! немає даних для {t}")
            continue
        s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
        # yfinance датує тижневу свічку понеділком; на всяк випадок вирівнюємо
        s.index = s.index - pd.to_timedelta(s.index.weekday, unit="D")
        prices[t] = s[~s.index.duplicated(keep="last")].sort_index()

    # Денні ціни за останні дні: точна остання ціна і дата, навіть посеред тижня
    daily = {}
    dd = yf.download(tickers, period="15d", interval="1d", auto_adjust=True,
                     progress=False, group_by="ticker", threads=True)
    for t in tickers:
        try:
            c = dd[t]["Close"].dropna()
        except KeyError:
            continue
        if len(c):
            idx = pd.to_datetime(c.index).tz_localize(None).normalize()
            daily[t] = (idx[-1], float(c.iloc[-1]))
    return prices, daily


def load_from_csv(path: str) -> dict:
    df = pd.read_csv(path, parse_dates=["date"])
    prices = {}
    for t, g in df.groupby("ticker"):
        s = g.set_index("date")["adjclose"].astype(float).sort_index()
        prices[t] = s[~s.index.duplicated(keep="last")]
    return prices, {}


def r2(x: float):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 2)


def build(prices: dict, daily: dict) -> dict:
    today = datetime.now(timezone.utc)

    # Підставляємо останню денну ціну в тиждень, до якого вона належить.
    # Так поточний (ще не завершений) тиждень рахується від закриття минулої п'ятниці.
    as_of = None
    for t, (d, close) in daily.items():
        s = prices.get(t)
        if s is None or not len(s):
            continue
        monday = d - pd.Timedelta(days=d.weekday())
        if monday >= s.index[-1]:
            s = s.copy()
            s.loc[monday] = close
            prices[t] = s.sort_index()
        as_of = d if as_of is None else max(as_of, d)
    if as_of is None:
        as_of = max(s.index[-1] for s in prices.values() if len(s)) + pd.Timedelta(days=4)

    last_monday = max(s.index[-1] for s in prices.values() if len(s))
    live_week = None
    if as_of < last_monday + pd.Timedelta(days=4):   # п'ятниця ще не настала — тиждень триває
        live_week = int(last_monday.isocalendar()[1])
    current_year = None
    for s in prices.values():
        if len(s):
            current_year = max(current_year or 0, s.index[-1].isocalendar()[0])

    rows, season = [], {}
    for t, name, group, name_en, group_en in ETFS:
        s = prices.get(t)
        if s is None or len(s) < 2:
            continue
        ret = (s / s.shift(1) - 1) * 100          # зміна за тиждень, %
        ret = ret.dropna()

        weeks_cur = {}
        by_year = {}
        for d, v in ret.items():
            y, w, _ = d.isocalendar()
            if y >= FIRST_SEASON_YEAR:
                by_year.setdefault(str(y), {})[f"W{w}"] = r2(v)
            if y == current_year:
                weeks_cur[f"W{w}"] = r2(v)

        last4 = r2((s.iloc[-1] / s.iloc[-5] - 1) * 100) if len(s) > 5 else None
        rows.append({
            "ticker": t,
            "name": name,
            "group": group,
            "name_en": name_en,
            "group_en": group_en,
            "price": r2(daily[t][1]) if t in daily else r2(s.iloc[-1]),
            "last_date": s.index[-1].strftime("%Y-%m-%d"),
            "last4": last4,
            "weeks": weeks_cur,
        })
        season[t] = by_year

    return {
        "updated": today.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "current_year": current_year,
        "as_of": as_of.strftime("%Y-%m-%d"),
        "live_week": live_week,
        "source": "Yahoo Finance",
        "etfs": rows,
        "season": season,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-csv", help="CSV з колонками ticker,date,adjclose замість завантаження з Yahoo")
    args = ap.parse_args()

    print("Завантажую ціни…")
    prices, daily = load_from_csv(args.from_csv) if args.from_csv else load_from_yahoo()
    print(f"  отримано {len(prices)} ETF")

    data = build(prices, daily)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Готово: {OUT} ({OUT.stat().st_size // 1024} КБ), оновлено {data['updated']}")


if __name__ == "__main__":
    main()

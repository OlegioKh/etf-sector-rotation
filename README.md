# Куди йдуть гроші: ротація секторів

Інтерактивний дашборд, який показує тижневу динаміку 28 секторних ETF (S&P 500, технології, банки, енергетика, золото, Bitcoin, Китай та інші) і їхню сезонність за останні 10 років.

**Що на сторінці**

- Перемикач мови UA / EN (посилання з `?lang=en` одразу відкриває англійську версію).
- Лідери й аутсайдери останнього тижня і останніх 4 тижнів.
- Теплова карта тижневих змін ціни за поточний рік, найновіший тиждень зліва.
- Сезонність: для обраного ETF зміна кожного тижня року з 2016-го, середнє значення і частка років, коли тиждень закривався в плюсі.

**Як це працює**

- `update_data.py` — Python-скрипт, який завантажує тижневі ціни з Yahoo Finance (`yfinance`), рахує зміни і зберігає `data/data.json`.
- `index.html` — статична сторінка на чистому JavaScript, яка читає `data/data.json`.
- `.github/workflows/update-data.yml` — GitHub Actions щосуботи запускає скрипт і зберігає нові дані, тож сайт оновлюється сам.

Стек: Python, pandas, yfinance, HTML/CSS/JavaScript, GitHub Actions, GitHub Pages.

## Запуск локально

```bash
pip install -r requirements.txt
python update_data.py          # оновити data/data.json
python -m http.server 8000     # відкрити http://localhost:8000
```

## Як змінити список ETF

Відкрий `update_data.py` і відредагуй список `ETFS` (тикер, назва, група). Після цього запусти скрипт або workflow.

---

*Дані: Yahoo Finance. Проєкт має навчальний характер і не є інвестиційною порадою.*

**English summary:** Bilingual (UA/EN) sector rotation dashboard tracking weekly performance of 28 sector ETFs and 10-year weekly seasonality. Data pipeline in Python (pandas, yfinance), auto-updated weekly via GitHub Actions, hosted on GitHub Pages.

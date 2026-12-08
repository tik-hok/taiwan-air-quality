"""產生 data.json：全台 22 縣市每日平均空品（CAMS 全球模式，經 Open-Meteo 取得）。
用法：python tools/build_data.py   （在 taiwan-air-quality 資料夾內執行）
"""
import json, time, urllib.request, urllib.parse, datetime as dt, os, statistics

COUNTIES = [
    ("臺北市", "北部", 25.0375, 121.5637), ("新北市", "北部", 25.0120, 121.4657),
    ("基隆市", "北部", 25.1283, 121.7419), ("桃園市", "北部", 24.9937, 121.3010),
    ("新竹市", "北部", 24.8039, 120.9647), ("新竹縣", "北部", 24.8270, 121.0128),
    ("宜蘭縣", "東部", 24.7570, 121.7533), ("苗栗縣", "中部", 24.5602, 120.8214),
    ("臺中市", "中部", 24.1477, 120.6736), ("彰化縣", "中部", 24.0809, 120.5385),
    ("南投縣", "中部", 23.9097, 120.6839), ("雲林縣", "中部", 23.7092, 120.4313),
    ("嘉義市", "南部", 23.4801, 120.4491), ("嘉義縣", "南部", 23.4588, 120.2930),
    ("臺南市", "南部", 22.9997, 120.2270), ("高雄市", "南部", 22.6273, 120.3014),
    ("屏東縣", "南部", 22.6727, 120.4880), ("花蓮縣", "東部", 23.9910, 121.6114),
    ("臺東縣", "東部", 22.7583, 121.1444), ("澎湖縣", "離島", 23.5711, 119.5793),
    ("金門縣", "離島", 24.4368, 118.3186), ("連江縣", "離島", 26.1505, 119.9499),
]
VARS = ["pm2_5", "pm10", "ozone", "nitrogen_dioxide"]
START = dt.date(2022, 8, 1)
URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def fetch(a, b):
    q = urllib.parse.urlencode({
        "latitude": ",".join(str(c[2]) for c in COUNTIES),
        "longitude": ",".join(str(c[3]) for c in COUNTIES),
        "hourly": ",".join(VARS), "timezone": "Asia/Taipei",
        "start_date": a.isoformat(), "end_date": b.isoformat(),
    })
    for attempt in range(5):
        try:
            with urllib.request.urlopen(URL + "?" + q, timeout=180) as r:
                return json.load(r)
        except Exception as e:  # rate limit → wait a minute
            print("  retry", attempt, e); time.sleep(65)
    raise SystemExit("fetch failed")


def main():
    end = dt.date.today() - dt.timedelta(days=1)
    days = (end - START).days + 1
    out = {v: [[None] * days for _ in COUNTIES] for v in VARS}
    a = START
    while a <= end:
        b = min(dt.date(a.year, 12, 31), end)
        print("fetch", a, b)
        res = fetch(a, b)
        for ci, loc in enumerate(res):
            h = loc["hourly"]
            by_day = {}
            for i, t in enumerate(h["time"]):
                by_day.setdefault(t[:10], []).append(i)
            for d, idx in by_day.items():
                k = (dt.date.fromisoformat(d) - START).days
                for v in VARS:
                    vals = [h[v][i] for i in idx if h[v][i] is not None]
                    if len(vals) >= 18:
                        out[v][ci][k] = round(statistics.fmean(vals), 1)
        a = b + dt.timedelta(days=1)
        if a <= end:
            time.sleep(62)
    data = {
        "source": "CAMS global (Copernicus) via Open-Meteo",
        "generated": dt.datetime.now().isoformat(timespec="minutes"),
        "start": START.isoformat(), "end": end.isoformat(),
        "counties": [{"name": c[0], "region": c[1], "lat": c[2], "lon": c[3]} for c in COUNTIES],
        "vars": out,
    }
    path = os.path.join(os.path.dirname(__file__), "..", "data.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote", path, days, "days")


if __name__ == "__main__":
    main()

"""Monthly tower transfer benchmark. Run from the project root."""
from pathlib import Path
import hashlib
import json
from urllib.request import urlopen

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

BASE = "https://huggingface.co/datasets/ymsun99/X-MethaneWet/resolve/c445a98ffb0a99407cf7db7ca234901ae2e8cc98/FLUXNET-CH4/"
FILES = {
    "FLUXNET_CH4_2024.csv": "b11ed1a9ccd0e78cc9bdb7f2833c80c42798c59672f6732e4ed30e1fbb58a488",
    "FLUXNET_T1_DD.csv": "23138daeefefb88f0520b28fa03828c9f1750b5ed2f9588c5b8944946f3eb73b",
}
TARGET = "FCH4_F_ANNOPTLM"
FEATURES = ["TA_F", "VPD_F", "P_F", "lat", "sin", "cos"]
OUT = Path("docs")


def source(name):
    path = Path("data") / name
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        with urlopen(BASE + name, timeout=120) as response:
            path.write_bytes(response.read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != FILES[name]:
        raise ValueError(f"Unexpected file contents: {name}")
    return pd.read_csv(path, na_values=[-9999])


def prepare():
    meta = source("FLUXNET_CH4_2024.csv").rename(columns={
        "SITE_ID": "id", "LOCATION_LAT": "lat", "LOCATION_LONG": "lon", "SITE_NAME": "name"})
    meta = meta[(meta.IGBP == "WET") & (meta["FLUXNET-CH4"] == "CC-BY-4.0")]
    daily = source("FLUXNET_T1_DD.csv")
    daily["id"] = daily.Site.str.replace(".", "-", regex=False)
    records = daily.merge(meta[["id", "lat", "lon", "name"]], validate="many_to_one", on="id")
    records["date"] = pd.to_datetime(records.TIMESTAMP)
    if records.duplicated(["id", "date"]).any():
        raise ValueError("Duplicate site-day")
    cols = [TARGET, "TA_F", "VPD_F", "P_F"]
    clean = records.dropna(subset=cols + ["lat", "lon"]).copy()
    if not np.isfinite(clean[cols]).all().all():
        raise ValueError("Non-finite values")
    clean["month"] = clean.date.dt.strftime("%Y-%m")
    by = clean.groupby(["id", "month"])
    m = by[cols].mean().join(by.size().rename("days")).reset_index()
    m = m[m.days >= 25].merge(meta[["id", "lat", "lon", "name"]], on="id")
    m["season"] = m.month.str[-2:].astype(int)
    m["sin"] = np.sin(m.season * np.pi / 6)
    m["cos"] = np.cos(m.season * np.pi / 6)
    print("Joined days, complete days, retained days, months, sites:",
          len(records), len(clean), m.days.sum(), len(m), m.id.nunique())
    print("Unmatched WET:", sorted(set(meta.id) - set(m.id)))
    return m


def distance(frame, site):
    lat, lon = np.radians(frame.lat), np.radians(frame.lon)
    y, x = np.radians([site.lat, site.lon])
    a = np.sin((lat-y)/2)**2 + np.cos(lat)*np.cos(y)*np.sin((lon-x)/2)**2
    return 12742 * np.arcsin(np.sqrt(a.clip(0, 1)))


def evaluate(m):
    outputs = []
    for key, test in m.groupby("id"):
        train = m[distance(m, test.iloc[0]) > 100]
        assert key not in set(train.id)
        test = test.copy()
        test["training_sites"] = train.id.nunique()
        test["baseline"] = test.season.map(train.groupby("season")[TARGET].median())
        models = {
            "rf": RandomForestRegressor(n_estimators=100, min_samples_leaf=5,
                                        max_features=0.8, n_jobs=1, random_state=42),
            "xgb": XGBRegressor(n_estimators=100, max_depth=3, learning_rate=0.05,
                                tree_method="hist", n_jobs=1, random_state=42),
        }
        for label, model in models.items():
            model.fit(train[FEATURES], train[TARGET])
            test[label] = model.predict(test[FEATURES])
        outputs.append(test)
    return pd.concat(outputs).sort_values(["id", "month"])


def summarize(frame):
    rows = []
    for key, group in frame.groupby("id"):
        for method in ["baseline", "rf", "xgb"]:
            error = group[method] - group[TARGET]
            rows.append(dict(id=key, method=method, mae=error.abs().mean(),
                             bias=error.mean(), rmse=np.sqrt((error**2).mean())))
    scores = pd.DataFrame(rows)
    table = scores.pivot(index="id", columns="method", values="mae")
    rng = np.random.default_rng(42)
    draws = rng.integers(len(table), size=(5000, len(table)))
    stats = {}
    for name in table:
        delta = table[name] - table.baseline
        ci = np.quantile(delta.to_numpy()[draws].mean(axis=1), [.025, .975])
        stats[name] = [round(float(v), 2) for v in
                       (table[name].mean(), delta.mean(), *ci, (delta < 0).sum())]
    return scores, stats


def main():
    OUT.mkdir(exist_ok=True)
    result = evaluate(prepare())
    scores, stats = summarize(result)
    print(stats)
    result.to_csv(OUT/"predictions.csv", index=False, float_format="%.6f", lineterminator="\n")
    scores.to_csv(OUT/"scores.csv", index=False, float_format="%.6f", lineterminator="\n")
    payload = {"metrics": stats, "sites": []}
    for key, g in result.groupby("id"):
        s = g.iloc[0]
        rows = g[["month", TARGET, "baseline", "rf", "xgb", "days"]]
        payload["sites"].append(dict(id=key, name=s["name"], lat=float(s.lat), lon=float(s.lon),
                                     n=int(s.training_sites), rows=json.loads(rows.to_json(orient="values", double_precision=3))))
    (OUT/"data.js").write_text("window.wetlandData="+json.dumps(payload, allow_nan=False)+";\n",
                               encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

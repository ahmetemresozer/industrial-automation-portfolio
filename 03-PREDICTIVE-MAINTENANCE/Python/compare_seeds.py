"""
Proje 03 - Güvenilir karşılaştırma: aynı testi farklı rastgele verilerle N kez tekrarla

Tek bir veri setinde iyi çıkan sonuç şans olabilir. Burada her turda yeni rastgele veri üretip
eşik yöntemini, Isolation Forest'ı ve ikisinin birleşimini (hibrit) tekrar tekrar deneriz.
Çıktı: her senaryo ve yöntem için
  yakalama oranı : arızanın kaç turda yakalandığı
  medyan gecikme : yakalanan turlarda ilk alarma kadar geçen süre (saniye)
  yanlış alarm   : sağlıklı kısımda alarm gören tur oranı
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")   # grafik penceresi açma

import detect_iforest as di
import detect_thresholds as dt
import generate_data as gd

N_RUNS = 20
ROOT = Path(__file__).resolve().parent.parent
OUT_CSV = ROOT / "Analysis" / "method_comparison_repeated.csv"


def one_run(seed):
    rng = np.random.default_rng(seed)
    names = ["normal"] + [k for k in gd.FAULTS if k != di.EXTRA]
    gd.FAULTS[di.EXTRA] = {"current_mA": 62.2, "vibration_mg": 84.4, "temperature_C": 36.4}
    frames = [gd.make_scenario(n, rng) for n in names]
    frames.append(gd.make_scenario(di.EXTRA, np.random.default_rng(seed + 1000)))
    df = dt.add_rolling(pd.concat(frames, ignore_index=True))

    th = dt.learn_thresholds(df)
    df = dt.classify(df, th)
    df["th_flag"] = df["state"] > 0
    model, thr = di.train_model(df)
    df = di.add_iforest_state(df, model, thr)
    df["both_flag"] = df["th_flag"] | df["if_flag"]

    out = []
    for method, col in [("threshold", "th_flag"), ("iforest", "if_flag"), ("hybrid", "both_flag")]:
        for scen, (false_rate, delay) in di.delay_and_false_alarm(df, col).items():
            out.append({"seed": seed, "scenario": scen, "method": method,
                        "false_alarm": false_rate > 0, "delay": delay})
    return out


def main():
    rows = []
    for seed in range(N_RUNS):
        rows += one_run(seed)
    res = pd.DataFrame(rows)

    def summarize(g):
        caught = g["delay"].notna()
        return pd.Series({
            "caught_%": round(caught.mean() * 100),
            "median_delay_s": g.loc[caught, "delay"].median() if caught.any() else np.nan,
            "runs_with_false_alarm_%": round(g["false_alarm"].mean() * 100),
        })

    parts = []
    for (scen, method), g in res.groupby(["scenario", "method"]):
        row = summarize(g)
        row["scenario"], row["method"] = scen, method
        parts.append(row)
    table = pd.DataFrame(parts)
    fault_table = table[table["scenario"] != "normal"]
    print(f"{N_RUNS} farklı rastgele veri setiyle sonuçlar\n")
    print(fault_table.pivot(index="scenario", columns="method",
                            values=["caught_%", "median_delay_s", "runs_with_false_alarm_%"]).to_string())
    print("\nSağlıklı motor (normal senaryo) yanlış alarm oranı:")
    print(table[table["scenario"] == "normal"][["method", "runs_with_false_alarm_%"]].to_string(index=False))
    OUT_CSV.parent.mkdir(exist_ok=True)
    table.to_csv(OUT_CSV, index=False)
    print("Kaydedildi:", OUT_CSV)


if __name__ == "__main__":
    main()
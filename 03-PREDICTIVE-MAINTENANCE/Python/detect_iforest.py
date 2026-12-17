"""
Proje 03 - Isolation Forest ile anomali tespiti ve eşik yöntemiyle karşılaştırma

Fikir: Modeli SADECE sağlıklı motor verisiyle eğitiriz. Model "sağlıklı motor üç sinyalde
birlikte nasıl görünür" öğrenir. Sonra her yeni ölçüme "bu, öğrendiğine ne kadar benziyor?"
diye bir puan verir. Düşük puan = alışılmadık = anomali.

Eşik yönteminden farkı: üç sinyale AYRI AYRI değil, BİRLİKTE bakar.

Not: 'subtle_combo' senaryosu bu karşılaştırma için bilerek eklenmiş ZOR bir durumdur:
üç sinyal aynı anda küçük miktarda yükselir, hiçbiri tek başına kendi eşiğini aşmaz.
Bu senaryo CSV'de yoktur, bellekte üretilir.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

import detect_thresholds as dt     # önceki adımdaki fonksiyonları yeniden kullanıyoruz
import generate_data as gd

ROOT = Path(__file__).resolve().parent.parent
OUT_PNG = ROOT / "Analysis" / "iforest_detection.png"
OUT_CSV = ROOT / "Analysis" / "method_comparison.csv"

FEATURES = [s + "_avg" for s in dt.SIGNALS]    # 30 sn hareketli ortalamalar
SCORE_PERCENTILE = 0.5   # eğitim puanlarının en düşük %0,5'i = alarm eşiği
EXTRA = "subtle_combo"
TRAIN_UNTIL_S = 420      # eğitim verisi: sağlıklı kısmın ilk 7 dakikası
TEST_FROM_S = 450        # yanlış alarm testi: sağlıklı kısmın 450. saniyesinden sonrası (model görmedi)


def build_dataset():
    df = pd.read_csv(dt.CSV_FILE)
    # Zor senaryo: üç sinyal birlikte hafifçe yükselir (her biri kendi eşiğinin altında kalır)
    gd.FAULTS[EXTRA] = {"current_mA": 62.2, "vibration_mg": 84.4, "temperature_C": 36.4}
    extra = gd.make_scenario(EXTRA, np.random.default_rng(7))
    return pd.concat([df, extra], ignore_index=True)


def train_model(df):
    # Eğitim: tüm senaryoların SAĞLIKLI kısmından, yalnızca ilk TRAIN_UNTIL_S saniye.
    # Böylece model sağlıklı motorun farklı sıcaklık kaymalarını da görür.
    # Zor senaryo (subtle_combo) eğitime girmez.
    train = df[(df["severity"] == 0) & (df["time_s"] < TRAIN_UNTIL_S) & (df["scenario"] != EXTRA)]
    train = train.dropna(subset=FEATURES)
    model = IsolationForest(n_estimators=200, random_state=42)
    model.fit(train[FEATURES])
    train_scores = model.score_samples(train[FEATURES])
    threshold = np.percentile(train_scores, SCORE_PERCENTILE)
    return model, threshold


def add_iforest_state(df, model, threshold):
    ok = df[FEATURES].notna().all(axis=1)
    df["if_score"] = np.nan
    df.loc[ok, "if_score"] = model.score_samples(df.loc[ok, FEATURES])
    below = (df["if_score"] < threshold)
    df["if_flag"] = df.assign(_b=below).groupby("scenario")["_b"].transform(dt.persistent)
    return df


def delay_and_false_alarm(df, flag_col):
    rows = {}
    for name, part in df.groupby("scenario", sort=False):
        healthy = part[(part["severity"] == 0) & (part["time_s"] >= TEST_FROM_S)]
        faulty = part[part["severity"] > 0]
        false_rate = round(healthy[flag_col].mean() * 100, 2)
        hit = faulty[faulty[flag_col]]
        delay = int(hit["time_s"].iloc[0] - faulty["time_s"].iloc[0]) if not hit.empty and not faulty.empty else None
        rows[name] = (false_rate, delay)
    return rows


def plot(df, threshold):
    scenarios = list(df["scenario"].unique())
    fig, axes = plt.subplots(len(scenarios), 1, figsize=(11, 12), sharex=True)
    for ax, name in zip(axes, scenarios):
        part = df[df["scenario"] == name]
        t = part["time_s"] / 60
        ax.plot(t, part["if_score"], color="tab:blue", linewidth=0.8)
        ax.axhline(threshold, color="red", linestyle="--", linewidth=1)
        faulty = part[part["severity"] > 0]
        if not faulty.empty:
            ax.axvline(faulty["time_s"].iloc[0] / 60, color="black", linestyle=":", linewidth=1)
        ax.fill_between(t, 0, 1, where=part["if_flag"].values, color="red", alpha=0.15,
                        transform=ax.get_xaxis_transform())
        ax.set_ylabel(name, rotation=0, ha="right", va="center")
        ax.grid(alpha=0.3)
    axes[-1].set_xlabel("Zaman (dk)")
    fig.suptitle("Isolation Forest puanı (düşük = alışılmadık). Kırmızı kesik: alarm eşiği, siyah noktalı: arıza başlangıcı")
    fig.tight_layout()
    OUT_PNG.parent.mkdir(exist_ok=True)
    fig.savefig(OUT_PNG, dpi=120)
    print("Kaydedildi:", OUT_PNG)
    plt.show()


def main():
    df = build_dataset()
    df = dt.add_rolling(df)

    # 1) Eşik yöntemi (önceki adım)
    th = dt.learn_thresholds(df)
    df = dt.classify(df, th)
    df["th_flag"] = df["state"] > 0

    # 2) Isolation Forest
    model, score_threshold = train_model(df)
    df = add_iforest_state(df, model, score_threshold)

    df["both_flag"] = df["th_flag"] | df["if_flag"]     # hibrit: biri alarm verirse alarm

    th_res = delay_and_false_alarm(df, "th_flag")
    if_res = delay_and_false_alarm(df, "if_flag")
    both_res = delay_and_false_alarm(df, "both_flag")

    table = pd.DataFrame({
        "scenario": list(th_res),
        "threshold_false_%": [th_res[k][0] for k in th_res],
        "threshold_delay_s": [th_res[k][1] for k in th_res],
        "iforest_false_%": [if_res[k][0] for k in th_res],
        "iforest_delay_s": [if_res[k][1] for k in th_res],
        "hybrid_false_%": [both_res[k][0] for k in th_res],
        "hybrid_delay_s": [both_res[k][1] for k in th_res],
    })
    print("Eşik yöntemi ile Isolation Forest karşılaştırması")
    print("(delay: arıza başlangıcından ilk alarma kadar geçen saniye; boş = hiç yakalayamadı)\n")
    print(table.to_string(index=False))
    table.to_csv(OUT_CSV, index=False)
    plot(df, score_threshold)


if __name__ == "__main__":
    main()
"""
Proje 03 - Eşik tabanlı durum tespiti (Normal / Uyarı / Arıza)

Yöntem (endüstride yaygın, basit ve açıklanabilir):
  1. Gürültüyü azaltmak için hareketli ortalama al (WINDOW saniye).
  2. Eşikleri SAĞLIKLI motorun verisinden hesapla: ortalama + k * standart sapma.
  3. Eşik aşımı belirli bir süre (PERSIST saniye) kesintisiz sürerse durumu değiştir.
     Tek bir gürültü sıçraması alarm vermez.
  4. Hangi sinyallerin eşiği aştığına bakarak arıza türünü tahmin et (parmak izi).
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "Dataset" / "synthetic_motor_data.csv"
OUT_PNG = ROOT / "Analysis" / "threshold_detection.png"
OUT_CSV = ROOT / "Analysis" / "threshold_summary.csv"

SIGNALS = ["current_mA", "temperature_C", "vibration_mg"]
WINDOW = 30        # hareketli ortalama penceresi (saniye)
PERSIST = 20       # eşik aşımı en az bu kadar saniye sürerse geçerli say
K_WARN = 4         # uyarı eşiği: ortalama + 4 sigma
K_FAULT = 10       # arıza eşiği: ortalama + 10 sigma
STATE_NAMES = {0: "Normal", 1: "Uyarı", 2: "Arıza"}


def add_rolling(df):
    """Her senaryo için hareketli ortalamayı hesaplar."""
    for s in SIGNALS:
        df[s + "_avg"] = (
            df.groupby("scenario")[s].transform(lambda x: x.rolling(WINDOW, min_periods=WINDOW).mean())
        )
    return df


def learn_thresholds(df):
    """Eşikleri yalnızca 'normal' senaryonun verisinden öğrenir."""
    healthy = df[df["scenario"] == "normal"]
    thresholds = {}
    for s in SIGNALS:
        mean = healthy[s].mean()
        sigma = healthy[s + "_avg"].std()   # hareketli ortalamanın dalgalanması
        thresholds[s] = {
            "mean": mean,
            "sigma": sigma,
            "warn": mean + K_WARN * sigma,
            "fault": mean + K_FAULT * sigma,
        }
    return thresholds


def persistent(condition):
    """Koşul PERSIST saniye kesintisiz doğruysa True."""
    return condition.astype(int).rolling(PERSIST, min_periods=PERSIST).min().fillna(0).astype(bool)


def classify(df, th):
    """Her sinyal için durum (0/1/2) ve toplam durum hesaplar."""
    for s in SIGNALS:
        warn = df.groupby("scenario")[s + "_avg"].transform(lambda x: persistent(x > th[s]["warn"]))
        fault = df.groupby("scenario")[s + "_avg"].transform(lambda x: persistent(x > th[s]["fault"]))
        df[s + "_state"] = np.where(fault, 2, np.where(warn, 1, 0))
    df["state"] = df[[s + "_state" for s in SIGNALS]].max(axis=1)
    return df


def diagnose(row):
    """Hangi sinyaller yükselmiş? Parmak izine göre arıza türü tahmini."""
    cur = row["current_mA_state"] > 0
    tmp = row["temperature_C_state"] > 0
    vib = row["vibration_mg_state"] > 0
    if not (cur or tmp or vib):
        return "yok"
    if cur and vib:
        return "sıkışma (akım+titreşim)"
    if cur:
        return "aşırı yük (akım)"
    if vib:
        return "rulman/dengesizlik (titreşim)"
    return "soğutma (sıcaklık)"


def summarize(df):
    """Senaryo başına: tespit gecikmesi ve yanlış alarm oranı."""
    rows = []
    for name, part in df.groupby("scenario", sort=False):
        part = part.reset_index(drop=True)
        healthy = part[part["severity"] == 0]
        faulty = part[part["severity"] > 0]
        false_rate = (healthy["state"] > 0).mean() * 100

        def first_time(level):
            hit = faulty[faulty["state"] >= level]
            if hit.empty:
                return None
            return int(hit["time_s"].iloc[0] - faulty["time_s"].iloc[0])

        last = faulty.iloc[-1] if not faulty.empty else None
        rows.append({
            "scenario": name,
            "false_alarm_%": round(false_rate, 2),
            "warning_delay_s": first_time(1),
            "fault_delay_s": first_time(2),
            "final_diagnosis": diagnose(last) if last is not None else "-",
        })
    return pd.DataFrame(rows)


def plot(df, th):
    scenarios = list(df["scenario"].unique())
    fig, axes = plt.subplots(len(scenarios), len(SIGNALS), figsize=(14, 12), sharex=True)
    titles = {"current_mA": "Akım (mA)", "temperature_C": "Sıcaklık (°C)", "vibration_mg": "Titreşim (mg)"}
    for r, name in enumerate(scenarios):
        part = df[df["scenario"] == name]
        for c, s in enumerate(SIGNALS):
            ax = axes[r, c]
            t = part["time_s"] / 60
            ax.plot(t, part[s], color="lightgray", linewidth=0.5)
            ax.plot(t, part[s + "_avg"], color="tab:blue", linewidth=1.2)
            ax.axhline(th[s]["warn"], color="orange", linestyle="--", linewidth=1)
            ax.axhline(th[s]["fault"], color="red", linestyle="--", linewidth=1)
            faulty = part[part["severity"] > 0]
            if not faulty.empty:
                ax.axvline(faulty["time_s"].iloc[0] / 60, color="black", linestyle=":", linewidth=1)
            # Uyarı ve arıza bölgelerini arka planda boya
            for level, color in [(1, "orange"), (2, "red")]:
                mask = (part[s + "_state"] == level).values
                ax.fill_between(t, 0, 1, where=mask, color=color, alpha=0.15, transform=ax.get_xaxis_transform())
            if r == 0:
                ax.set_title(titles[s])
            if c == 0:
                ax.set_ylabel(name)
            if r == len(scenarios) - 1:
                ax.set_xlabel("Zaman (dk)")
            ax.grid(alpha=0.3)
    fig.suptitle("Eşik tabanlı tespit (mavi: hareketli ortalama, turuncu: uyarı eşiği, kırmızı: arıza eşiği, siyah noktalı: arıza başlangıcı)")
    fig.tight_layout()
    OUT_PNG.parent.mkdir(exist_ok=True)
    fig.savefig(OUT_PNG, dpi=120)
    print("Kaydedildi:", OUT_PNG)
    plt.show()


def main():
    df = pd.read_csv(CSV_FILE)
    df = add_rolling(df)
    th = learn_thresholds(df)

    print("Öğrenilen eşikler (sağlıklı motor verisinden):")
    print(pd.DataFrame(th).T[["mean", "sigma", "warn", "fault"]].round(2))

    df = classify(df, th)
    summary = summarize(df)
    print("\nSonuçlar:")
    print(summary.to_string(index=False))

    OUT_CSV.parent.mkdir(exist_ok=True)
    summary.to_csv(OUT_CSV, index=False)
    plot(df, th)


if __name__ == "__main__":
    main()
"""
Proje 03 - Veri görselleştirme

CSV'yi okur, her senaryo için akım, sıcaklık ve titreşimi çizer.
Amaç: arızaların veride nasıl göründüğünü gözle görmek.
Grafik Analysis/overview.png olarak kaydedilir.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "Dataset" / "synthetic_motor_data.csv"
OUT_FILE = ROOT / "Analysis" / "overview.png"

SIGNALS = [
    ("current_mA", "Akım (mA)"),
    ("temperature_C", "Sıcaklık (°C)"),
    ("vibration_mg", "Titreşim (mg)"),
]
SCENARIOS = ["normal", "overload", "bearing", "cooling", "jam"]


def main():
    df = pd.read_csv(CSV_FILE)
    print("Satır sayısı:", len(df))
    print(df.head())

    fig, axes = plt.subplots(len(SCENARIOS), len(SIGNALS), figsize=(14, 12), sharex=True)

    for row, scenario in enumerate(SCENARIOS):
        part = df[df["scenario"] == scenario]
        for col, (signal, title) in enumerate(SIGNALS):
            ax = axes[row, col]
            ax.plot(part["time_s"] / 60, part[signal], linewidth=0.7)
            # Arızanın başladığı yeri (severity > 0) dikey çizgiyle göster
            faulty = part[part["severity"] > 0]
            if not faulty.empty:
                ax.axvline(faulty["time_s"].iloc[0] / 60, color="red", linestyle="--", linewidth=1)
            if row == 0:
                ax.set_title(title)
            if col == 0:
                ax.set_ylabel(scenario)
            if row == len(SCENARIOS) - 1:
                ax.set_xlabel("Zaman (dk)")
            ax.grid(alpha=0.3)

    fig.suptitle("Sentetik motor verisi: senaryolara göre sinyaller (kırmızı çizgi: arıza başlangıcı)")
    fig.tight_layout()

    OUT_FILE.parent.mkdir(exist_ok=True)
    fig.savefig(OUT_FILE, dpi=120)
    print("Kaydedildi:", OUT_FILE)
    plt.show()


if __name__ == "__main__":
    main()
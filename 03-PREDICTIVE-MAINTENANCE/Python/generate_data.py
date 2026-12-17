"""
Proje 03 - Sentetik motor verisi üretici

AMAÇ: Gerçek motor verisi gelmeden önce analiz kodunu (CSV, grafik, anomali tespiti)
geliştirmek için SENTETİK veri üretir. Bu veri gerçek ölçüm DEĞİLDİR.
Birimler Modbus register haritasıyla aynıdır: akım mA, sıcaklık °C, titreşim mg (ivme RMS).

Senaryolar:
  normal   : sağlıklı motor
  overload : aşırı yük  -> akım yavaşça yükselir
  bearing  : rulman/dengesizlik -> titreşim yükselir
  cooling  : soğutma problemi -> sıcaklık yükselir
  jam      : mekanik sıkışma -> akım ve titreşim birlikte yükselir
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42                  # aynı sayıyı verirsek her çalıştırmada aynı veri çıkar
SAMPLE_PERIOD_S = 1        # 1 saniyede bir örnek
NORMAL_SECONDS = 600       # her senaryoda ilk 10 dk sağlıklı
FAULT_SECONDS = 600        # sonraki 10 dk arıza yükselişi

# Sağlıklı motor ortalamaları ve gürültü miktarı (standart sapma)
BASE = {"current_mA": (60.0, 4.0), "temperature_C": (35.0, 0.3), "vibration_mg": (80.0, 8.0)}

# Arıza sonunda ulaşılan değerler: (sinyal, hedef değer)
FAULTS = {
    "overload": {"current_mA": 250.0},
    "bearing": {"vibration_mg": 300.0},
    "cooling": {"temperature_C": 75.0},
    "jam": {"current_mA": 350.0, "vibration_mg": 250.0},
}


def make_scenario(name, rng):
    """Bir senaryo için DataFrame üretir."""
    n_normal = NORMAL_SECONDS // SAMPLE_PERIOD_S
    n_fault = 0 if name == "normal" else FAULT_SECONDS // SAMPLE_PERIOD_S
    n = n_normal + n_fault + (n_normal if name == "normal" else 0)  # normal senaryo da 20 dk olsun

    # severity: 0 = sağlıklı, 1 = arıza tam seviyede
    severity = np.zeros(n)
    if n_fault:
        severity[n_normal:] = np.linspace(0, 1, n_fault)

    data = {}
    for col, (mean, std) in BASE.items():
        signal = rng.normal(mean, std, n)
        if col == "temperature_C":
            # Sıcaklık gürültüsüz sıçramaz, yavaş bir sürüklenme ekle
            signal += np.cumsum(rng.normal(0, 0.02, n))
        target = FAULTS.get(name, {}).get(col)
        if target is not None:
            signal += severity * (target - mean)
        data[col] = signal

    df = pd.DataFrame(data)
    df.insert(0, "time_s", np.arange(n) * SAMPLE_PERIOD_S)
    df["severity"] = severity.round(3)
    df["label"] = np.where(severity > 0, name, "normal")
    df.insert(0, "scenario", name)
    return df.round({"current_mA": 1, "temperature_C": 2, "vibration_mg": 1})


def main():
    rng = np.random.default_rng(SEED)
    frames = [make_scenario(name, rng) for name in ["normal", *FAULTS]]
    df = pd.concat(frames, ignore_index=True)

    out_dir = Path(__file__).resolve().parent.parent / "Dataset"
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / "synthetic_motor_data.csv"
    df.to_csv(out_file, index=False)

    print(f"Yazıldı: {out_file}")
    print(f"Toplam satır: {len(df)}")
    print(df.groupby("scenario")[["current_mA", "temperature_C", "vibration_mg"]].agg(["mean", "max"]).round(1))
    print(df["label"].value_counts())


if __name__ == "__main__":
    main()
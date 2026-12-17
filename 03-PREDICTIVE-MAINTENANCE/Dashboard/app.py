"""
Proje 03 - Motor durum izleme panosu (Streamlit)

Çalıştırma (proje klasöründen):
    streamlit run Dashboard\\app.py

Veri SENTETİKTİR. Gerçek motor verisi geldiğinde aynı pano gerçek veriyle çalışacak.
"""
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st

# Python klasöründeki önceki adımların kodunu kullan
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Python"))
import detect_iforest as di      # noqa: E402
import detect_thresholds as dt   # noqa: E402

STATE_TEXT = {0: "NORMAL", 1: "UYARI", 2: "ARIZA"}
STATE_COLOR = {0: "#1a9850", 1: "#f39c12", 2: "#d73027"}
SCENARIO_TEXT = {
    "normal": "Sağlıklı motor",
    "overload": "Aşırı yük",
    "bearing": "Rulman / dengesizlik",
    "cooling": "Soğutma problemi",
    "jam": "Mekanik sıkışma",
    "subtle_combo": "Hafif kombinasyon (zor senaryo)",
}
SIGNAL_TEXT = {
    "current_mA": ("Akım", "mA"),
    "temperature_C": ("Sıcaklık", "°C"),
    "vibration_mg": ("Titreşim", "mg"),
}


@st.cache_data(show_spinner="Model hazırlanıyor...")
def prepare():
    """Veriyi yükler, eşikleri öğrenir, Isolation Forest'ı eğitir. Bir kez çalışır."""
    df = dt.add_rolling(di.build_dataset())
    th = dt.learn_thresholds(df)
    df = dt.classify(df, th)
    model, score_thr = di.train_model(df)
    df = di.add_iforest_state(df, model, score_thr)
    df["overall"] = df[["state"]].assign(i=df["if_flag"].astype(int)).max(axis=1)
    return df, th


def draw_status(row):
    state = int(row["overall"])
    diagnosis = dt.diagnose(row) if row["state"] > 0 else (
        "Isolation Forest: üç sinyalin kombinasyonu alışılmadık" if row["if_flag"] else "yok")
    st.markdown(
        f"<div style='background:{STATE_COLOR[state]};color:white;padding:18px;border-radius:10px;"
        f"font-size:28px;font-weight:700;text-align:center'>{STATE_TEXT[state]}</div>",
        unsafe_allow_html=True,
    )
    st.write("")
    c1, c2 = st.columns(2)
    c1.markdown(f"**Tahmini arıza türü**  \n{diagnosis}")
    c2.markdown("**Isolation Forest**  \n" + ("Alışılmadık" if row["if_flag"] else "Normal"))


def draw_metrics(row, th):
    cols = st.columns(3)
    for col, s in zip(cols, dt.SIGNALS):
        name, unit = SIGNAL_TEXT[s]
        avg = row[s + "_avg"]
        delta = None if avg != avg else f"{avg - th[s]['mean']:+.1f} {unit} (normale göre)"
        col.metric(f"{name} ({unit})", f"{row[s]:.1f}", delta, delta_color="off")


def draw_charts(part, th):
    fig, axes = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
    for ax, s in zip(axes, dt.SIGNALS):
        name, unit = SIGNAL_TEXT[s]
        t = part["time_s"] / 60
        ax.plot(t, part[s], color="lightgray", linewidth=0.6)
        ax.plot(t, part[s + "_avg"], color="tab:blue", linewidth=1.4)
        ax.axhline(th[s]["warn"], color="orange", linestyle="--", linewidth=1)
        ax.axhline(th[s]["fault"], color="red", linestyle="--", linewidth=1)
        for level, color in [(1, "orange"), (2, "red")]:
            mask = (part[s + "_state"] == level).values
            ax.fill_between(t, 0, 1, where=mask, color=color, alpha=0.15, transform=ax.get_xaxis_transform())
        ax.set_ylabel(f"{name} ({unit})")
        ax.grid(alpha=0.3)
    axes[-1].set_xlabel("Zaman (dk)")
    axes[-1].set_xlim(0, 20)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def render(df_scn, t, th):
    part = df_scn[df_scn["time_s"] <= t]
    row = part.iloc[-1]
    left, right = st.columns([1, 2])
    with left:
        draw_status(row)
    with right:
        draw_metrics(row, th)
    draw_charts(part, th)


def main():
    st.set_page_config(page_title="Motor Durum İzleme", layout="wide")
    st.title("Motor durum izleme panosu")
    st.warning("Bu pano SENTETİK veriyle çalışıyor. Gerçek motor ölçümü değildir.", icon="⚠️")

    df, th = prepare()

    with st.sidebar:
        st.header("Ayarlar")
        scenario = st.selectbox("Senaryo", list(SCENARIO_TEXT), format_func=lambda k: SCENARIO_TEXT[k])
        df_scn = df[df["scenario"] == scenario].reset_index(drop=True)
        t_max = int(df_scn["time_s"].max())
        t_min = int(df_scn["time_s"].min()) + dt.WINDOW
        t = st.slider("Şimdiki zaman (saniye)", t_min, t_max, t_min, step=5)
        play = st.button("▶ Oynat (seçili andan sona)")
        st.caption("Motorun ilk 10 dakikası sağlıklıdır, arıza 10. dakikada başlar.")
        with st.expander("Eşikler (sağlıklı motordan öğrenildi)"):
            for s in dt.SIGNALS:
                name, unit = SIGNAL_TEXT[s]
                st.write(f"**{name}**: uyarı {th[s]['warn']:.1f} {unit}, arıza {th[s]['fault']:.1f} {unit}")

    area = st.empty()
    if play:
        for now in range(t, t_max + 1, 10):
            with area.container():
                render(df_scn, now, th)
            time.sleep(0.15)
    else:
        with area.container():
            render(df_scn, t, th)


main()
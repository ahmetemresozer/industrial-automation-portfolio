"""
Proje 02 - Hat kalitesi olcumu (baud hizi / kablo uzunlugu / sonlandirma karsilastirmasi)

Kullanim (ornek):
  python link_quality.py COM5 --baud 9600   --cable "20 cm"  --term yok
  python link_quality.py COM5 --baud 115200 --cable "10 m zil teli" --term "120 ohm, iki uc"

ESP32 firmware'indeki BAUD sabiti, --baud ile AYNI olmalidir.
Her kosu Documentation/link_quality.csv dosyasina bir satir olarak EKLENIR.
"""
import argparse, csv, datetime, statistics, time
from pathlib import Path
from error_tests import make_client, call, classify

OUT = Path(__file__).resolve().parent.parent / "Documentation" / "link_quality.csv"
FIELDS = ["zaman", "baud", "kablo", "sonlandirma", "okuma", "basarili", "hata",
          "hata_yuzdesi", "gecikme_min_ms", "gecikme_ort_ms", "gecikme_maks_ms", "hatali_okuma_numaralari", "not"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--baud", type=int, default=9600)
    ap.add_argument("--reads", type=int, default=1000)
    ap.add_argument("--cable", default="?", help="kablo aciklamasi, ornek: '10 m zil teli'")
    ap.add_argument("--term", default="?", help="sonlandirma aciklamasi, ornek: yok / '120 ohm, iki uc'")
    ap.add_argument("--note", default="")
    a = ap.parse_args()

    c = make_client(a.port, baud=a.baud)
    if not c.connect():
        raise SystemExit("Port acilamadi: " + a.port)
    times, failed = [], []
    for i in range(a.reads):
        t0 = time.perf_counter()
        rr = call(c.read_input_registers, 0, count=8)
        dt = (time.perf_counter() - t0) * 1000
        if classify(rr) == "OK":
            times.append(dt)
        else:
            failed.append(i)
        time.sleep(0.01)
    c.close()

    n_ok = a.reads - len(failed)
    pct = 100 * len(failed) / a.reads
    mn, avg, mx = ((min(times), statistics.mean(times), max(times)) if times else (0, 0, 0))
    print(f"baud={a.baud} kablo={a.cable} sonlandirma={a.term}")
    print(f"{n_ok}/{a.reads} basarili  (hata %{pct:.2f})  gecikme min/ort/maks = {mn:.0f}/{avg:.0f}/{mx:.0f} ms")
    if failed:
        print("hatali okuma numaralari (ilk 30):", failed[:30])

    OUT.parent.mkdir(exist_ok=True)
    new = not OUT.exists()
    with open(OUT, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({"zaman": datetime.datetime.now().isoformat(timespec="seconds"), "baud": a.baud,
                    "kablo": a.cable, "sonlandirma": a.term, "okuma": a.reads, "basarili": n_ok,
                    "hata": len(failed), "hata_yuzdesi": f"{pct:.2f}", "gecikme_min_ms": f"{mn:.0f}",
                    "gecikme_ort_ms": f"{avg:.0f}", "gecikme_maks_ms": f"{mx:.0f}",
                    "hatali_okuma_numaralari": " ".join(map(str, failed[:50])), "not": a.note})
    print("Satir eklendi:", OUT)


if __name__ == "__main__":
    main()

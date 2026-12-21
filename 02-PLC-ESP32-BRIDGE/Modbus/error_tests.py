"""
Proje 02 - Modbus hata senaryosu ve performans testleri

Kullanim (CMD):
    python error_tests.py COM5                 # otomatik + elle yapilan testler
    python error_tests.py COM5 --skip-manual   # yalniz otomatik testler

Sonuclar ../Documentation/test_results[_ETIKET].csv ve .md dosyalarina yazilir (--tag ile etiket verilir).
Beklenen davranislar ../Register-Map/modbus-register-map.md dosyasindaki senaryolara dayanir.
"""
import argparse
import csv
import inspect
import statistics
import time
from pathlib import Path

from pymodbus.client import ModbusSerialClient

SLAVE_ID = 1
BAUD = 9600
OUT_DIR = Path(__file__).resolve().parent.parent / "Documentation"


def make_client(port, baud=BAUD, timeout=0.5):
    # retries=0: her denemeyi kendimiz sayariz, kutuphane arka planda tekrar denemesin
    return ModbusSerialClient(port=port, baudrate=baud, bytesize=8, parity="N",
                              stopbits=1, timeout=timeout, retries=0)


def call(fn, *args, device_id=SLAVE_ID, **kwargs):
    """pymodbus surumune gore 'device_id' (yeni) veya 'slave' (eski) parametresini kullanir."""
    params = inspect.signature(fn).parameters
    key = "device_id" if "device_id" in params else "slave"
    try:
        return fn(*args, **kwargs, **{key: device_id})
    except Exception as exc:        # baglanti kopmasi gibi durumlar istisna olarak gelebilir
        return exc


def classify(rr):
    """Yaniti kisa bir etikete cevirir: OK, MODBUS ISTISNASI nn veya YANIT YOK / HATA."""
    if isinstance(rr, Exception):
        return f"YANIT YOK / HATA ({type(rr).__name__})"
    if not rr.isError():
        return "OK"
    code = getattr(rr, "exception_code", None)
    if code is not None:
        return f"MODBUS ISTISNASI {int(code):02d}"
    return "YANIT YOK / HATA"


results = []


def record(no, name, expected, actual, passed, note=""):
    results.append({"no": no, "senaryo": name, "beklenen": expected, "sonuc": actual,
                    "durum": "GECTI" if passed else "KALDI", "not": note})
    print(f"[{no:>2}] {'GECTI' if passed else 'KALDI':5} | {name} | beklenen: {expected} | sonuc: {actual} {note}")


def to_signed(v):
    return v - 0x10000 if v >= 0x8000 else v


def automatic_tests(port, reads=100):
    c = make_client(port)
    assert c.connect(), f"{port} acilamadi"

    # 1) Normal okuma
    rr = call(c.read_input_registers, 0, count=8)
    if classify(rr) == "OK":
        t = to_signed(rr.registers[0]) / 10
        record(1, "Normal okuma (IR 0-7)", "OK, sicaklik -55..125", f"OK, {t:.1f} C",
               -55 <= t <= 125)
    else:
        record(1, "Normal okuma (IR 0-7)", "OK", classify(rr), False)

    # 2) Gecerli holding yazma ve geri okuma
    wr = call(c.write_register, 1, 700)
    w_state = classify(wr)
    rr = call(c.read_holding_registers, 1, count=1)
    ok = classify(rr) == "OK" and rr.registers[0] == 700
    record(2, "Holding yazma (gecerli, HR1=700)", "yazilan deger geri okunur",
           classify(rr) + (f", HR1={rr.registers[0]}" if classify(rr) == "OK" else ""), ok,
           "" if w_state == "OK" else f"(yazma istegi basarisiz: {w_state}; okuma degil yazma kaybi)")
    call(c.write_register, 1, 600)

    # 3) Aralik disi holding yazma
    call(c.write_register, 1, 5000)
    time.sleep(1.5)
    rr = call(c.read_holding_registers, 1, count=1)
    val = rr.registers[0] if classify(rr) == "OK" else None
    record(3, "Holding yazma (aralik disi, HR1=5000)", "deger kabul edilmez (varsayilan 600'e doner)",
           f"HR1={val}", val == 600,
           "(mevcut yazilim istisna 03 yerine degeri sessizce geri alir)")

    # 4) Tanimsiz adres
    rr = call(c.read_input_registers, 100, count=1)
    record(4, "Tanimsiz adres (IR 100)", "MODBUS ISTISNASI 02", classify(rr),
           classify(rr) == "MODBUS ISTISNASI 02")

    # 5) Tanimli aralik disina tasan okuma
    rr = call(c.read_input_registers, 0, count=20)
    record(5, "Adet sinirini asan okuma (IR 0, 20 adet)", "MODBUS ISTISNASI 02", classify(rr),
           classify(rr) == "MODBUS ISTISNASI 02")

    # 6) Desteklenmeyen fonksiyon (FC 07)
    if hasattr(c, "read_exception_status"):
        rr = call(c.read_exception_status)
        record(6, "Desteklenmeyen fonksiyon (FC 07)", "MODBUS ISTISNASI 01", classify(rr),
               classify(rr) == "MODBUS ISTISNASI 01")
    else:
        record(6, "Desteklenmeyen fonksiyon (FC 07)", "MODBUS ISTISNASI 01", "pymodbus bu cagriyi sunmuyor", False)

    # 7) Coil yazma ve okuma (LED)
    call(c.write_coil, 0, True)
    rr = call(c.read_coils, 0, count=1)
    on = classify(rr) == "OK" and bool(rr.bits[0])
    call(c.write_coil, 0, False)
    rr2 = call(c.read_coils, 0, count=1)
    off = classify(rr2) == "OK" and not bool(rr2.bits[0])
    record(7, "Coil 0 yaz/oku (LED)", "acik sonra kapali okunur", f"acik={on}, kapali={off}", on and off)

    # 8) Yanlis slave adresi
    t0 = time.perf_counter()
    rr = call(c.read_input_registers, 0, count=1, device_id=5)
    dt = (time.perf_counter() - t0) * 1000
    record(8, "Yanlis slave adresi (5)", "yanit gelmez (timeout)", classify(rr),
           classify(rr) != "OK", f"({dt:.0f} ms bekledi)")
    c.close()

    # 9) Yanlis baud hizi
    c2 = make_client(port, baud=19200)
    if c2.connect():
        rr = call(c2.read_input_registers, 0, count=1)
        record(9, "Yanlis baud hizi (master 19200, slave 9600)", "gecerli yanit gelmez", classify(rr),
               classify(rr) != "OK")
        c2.close()

    # 10) Gecikme ve guvenilirlik olcumu
    c = make_client(port)
    c.connect()
    N = reads
    times, failed = [], []
    t_start = time.perf_counter()
    for i in range(N):
        t0 = time.perf_counter()
        rr = call(c.read_input_registers, 0, count=8)
        dt = (time.perf_counter() - t0) * 1000
        if classify(rr) == "OK":
            times.append(dt)
        else:
            failed.append(i)
        time.sleep(0.01)
    if times:
        stat = (f"{N - len(failed)}/{N} basarili, gecikme min/ort/maks = "
                f"{min(times):.0f}/{statistics.mean(times):.0f}/{max(times):.0f} ms")
    else:
        stat = f"0/{N} basarili"
    note = ""
    if failed:
        gaps = [b - a for a, b in zip(failed, failed[1:])]
        note = f"(basarisiz okuma numaralari: {failed[:20]}; aralarindaki fark: {gaps[:20]})"
    record(10, f"{N} ardisik okuma (8 register)", "hata yok", stat, not failed, note)
    print(f"      toplam sure: {time.perf_counter() - t_start:.1f} sn, ortalama dongu: "
          f"{(time.perf_counter() - t_start) / N * 1000:.0f} ms")
    c.close()


def wait_enter(msg):
    input(f"\n>>> {msg}\n    Hazir olunca Enter'a bas: ")


def manual_tests(port):
    c = make_client(port)
    c.connect()

    # 11) Kablo cekme
    wait_enter("RS485 hattindan A kablosunu CEK (ESP32 acik kalsin).")
    t0 = time.perf_counter()
    rr = call(c.read_input_registers, 0, count=1)
    dt = (time.perf_counter() - t0) * 1000
    record(11, "A kablosu cekildi", "timeout (yanit yok)", classify(rr), classify(rr) != "OK",
           f"({dt:.0f} ms)")
    wait_enter("A kablosunu geri TAK.")
    rr = call(c.read_input_registers, 0, count=1)
    record(12, "Kablo geri takildi", "haberlesme kendiliginden toparlanir", classify(rr),
           classify(rr) == "OK")

    # 13) Sensor baglantisi koparma
    wait_enter("DS18B20 DATA kablosunu CEK (ESP32 ve RS485 bagli kalsin).")
    time.sleep(3)
    rr = call(c.read_input_registers, 0, count=8)
    if classify(rr) == "OK":
        err, status = rr.registers[4], rr.registers[3]
        record(13, "DS18B20 koparildi", "ERROR_CODE=2, SENSOR_STATUS bit0=0",
               f"ERROR_CODE={err}, STATUS={status}", err == 2 and (status & 1) == 0)
    else:
        record(13, "DS18B20 koparildi", "ERROR_CODE=2", classify(rr), False)
    wait_enter("DS18B20 DATA kablosunu geri TAK.")
    time.sleep(3)
    rr = call(c.read_input_registers, 0, count=8)
    if classify(rr) == "OK":
        err = rr.registers[4]
        record(14, "DS18B20 geri takildi", "ERROR_CODE=0", f"ERROR_CODE={err}", err == 0)
    else:
        record(14, "DS18B20 geri takildi", "ERROR_CODE=0", classify(rr), False)
    c.close()


def save(tag=""):
    suffix = f"_{tag}" if tag else ""
    OUT_DIR.mkdir(exist_ok=True)
    keys = ["no", "senaryo", "beklenen", "sonuc", "durum", "not"]
    with open(OUT_DIR / f"test_results{suffix}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(results)
    lines = ["| # | Senaryo | Beklenen | Sonuc | Durum | Not |", "|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['no']} | {r['senaryo']} | {r['beklenen']} | {r['sonuc']} | {r['durum']} | {r['not']} |")
    (OUT_DIR / f"test_results{suffix}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    passed = sum(r["durum"] == "GECTI" for r in results)
    print(f"\n{passed}/{len(results)} test gecti. Kaydedildi: {OUT_DIR}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--skip-manual", action="store_true")
    ap.add_argument("--tag", default="", help="dosya adina eklenir, ornek: v1_1000ms")
    ap.add_argument("--reads", type=int, default=100, help="test 10'daki okuma sayisi")
    args = ap.parse_args()
    automatic_tests(args.port, args.reads)
    if not args.skip_manual:
        manual_tests(args.port)
    save(args.tag)


if __name__ == "__main__":
    main()

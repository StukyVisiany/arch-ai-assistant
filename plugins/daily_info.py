import requests

def cek_cuaca(kota: str = "Sidoarjo") -> str:
    """Mengecek prakiraan cuaca terkini untuk kota tertentu (default: Sidoarjo)."""
    try:
        url = f"https://wttr.in{requests.utils.quote(kota)}?format=%l:+%C,+Suhu+%t,+Kelembapan+%h,+Angin+%w"
        resp = requests.get(url, timeout=8)
        if resp.status_code == 200:
            return resp.text.strip()
        return f"Gagal mengambil data cuaca untuk {kota}."
    except Exception as e:
        return f"Error cuaca: {e}"

def cek_jadwal_sholat(kota: str = "Sidoarjo") -> str:
    """Mengecek jadwal waktu sholat hari ini untuk wilayah Sidoarjo atau kota lain di Indonesia."""
    try:
        url = f"https://aladhan.com{requests.utils.quote(kota)}&country=Indonesia&method=20"
        resp = requests.get(url, timeout=8).json()
        t = resp["data"]["timings"]
        tgl = resp["data"]["date"]["readable"]
        return (
            f"Jadwal Sholat {kota} ({tgl}): "
            f"Subuh {t['Fajr']}, Dzuhur {t['Dhuhr']}, Ashar {t['Asr']}, "
            f"Maghrib {t['Maghrib']}, Isya {t['Isha']}."
        )
    except Exception as e:
        return f"Gagal mengambil jadwal sholat: {e}"

TOOLS = [cek_cuaca, cek_jadwal_sholat]

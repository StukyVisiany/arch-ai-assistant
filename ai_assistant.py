#!/usr/bin/env python3
import os
import sys
import math
import shutil
import datetime
import webbrowser
import subprocess
import importlib.util
from pathlib import Path
from google import genai
from google.genai import types
from ddgs import DDGS
import requests
import psutil
from overlay_ui import tampilkan_popup, jalankan_chat_overlay

# --- DAFTAR TOOLS / FUNGSI SISTEM ---

def cek_status_sistem() -> str:
    """Mengecek penggunaan CPU, penggunaan RAM, dan suhu CPU saat ini di Arch Linux."""
    cpu_persen = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory()
    ram_terpakai_gb = ram.used / (1024 ** 3)
    ram_total_gb = ram.total / (1024 ** 3)

    suhu_info = "Tidak terdeteksi"
    try:
        temps = psutil.sensors_temperatures()
        if temps:
            for nama_chip, daftar_sensor in temps.items():
                for s in daftar_sensor:
                    if s.current and s.current > 0:
                        suhu_info = f"{s.current:.1f}°C ({nama_chip})"
                        break
                if suhu_info != "Tidak terdeteksi":
                    break
    except Exception:
        pass

    if suhu_info == "Tidak terdeteksi":
        for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*/temp")):
            try:
                nilai = int(zone.read_text().strip()) / 1000.0
                if 10 < nilai < 120:
                    suhu_info = f"{nilai:.1f}°C"
                    break
            except Exception:
                continue

    return (
        f"CPU: {cpu_persen}% | "
        f"RAM: {ram_terpakai_gb:.2f} GB / {ram_total_gb:.2f} GB ({ram.percent}%) | "
        f"Suhu CPU: {suhu_info}"
    )

def buka_aplikasi(nama_aplikasi: str) -> str:
    """Membuka aplikasi desktop yang terpasang di menu KDE Plasma (misal: Horizon, System Settings, Firefox, Dolphin)."""
    kata_kunci = nama_aplikasi.lower().strip()
    
    lokasi_desktop = [
        Path.home() / ".local/share/applications",
        Path("/usr/share/applications"),
        Path("/var/lib/flatpak/exports/share/applications"),
    ]

    kandidat = []
    for folder in lokasi_desktop:
        if not folder.exists():
            continue
        for file_desktop in folder.rglob("*.desktop"):
            try:
                isi = file_desktop.read_text(encoding="utf-8", errors="ignore")
                nama_tampil = ""
                exec_cmd = ""
                work_dir = None
                no_display = False

                for baris in isi.splitlines():
                    if baris.startswith("Name=") and not nama_tampil:
                        nama_tampil = baris.split("=", 1)[1].strip()
                    elif baris.startswith("Exec=") and not exec_cmd:
                        exec_cmd = baris.split("=", 1)[1].strip()
                    elif baris.startswith("Path=") and not work_dir:
                        work_dir = os.path.expanduser(baris.split("=", 1)[1].strip())
                    elif baris.strip().lower() == "nodisplay=true":
                        no_display = True

                if no_display or not exec_cmd:
                    continue

                if kata_kunci in nama_tampil.lower() or kata_kunci in file_desktop.stem.lower():
                    for token in ["%U", "%u", "%F", "%f", "%i", "%c", "%k"]:
                        exec_cmd = exec_cmd.replace(token, "")
                    exec_cmd = exec_cmd.strip()

                    bin_utama = exec_cmd.split()[0].strip('"').strip("'")
                    if os.path.isabs(bin_utama) and not os.path.exists(bin_utama):
                        continue
                    if not os.path.isabs(bin_utama) and not shutil.which(bin_utama):
                        continue

                    if not work_dir and os.path.isabs(bin_utama):
                        work_dir = os.path.dirname(bin_utama)

                    kandidat.append((nama_tampil or file_desktop.stem, exec_cmd, work_dir, file_desktop))
            except Exception:
                continue

    if kandidat:
        kandidat.sort(key=lambda x: len(x[0]))
        nama_cocok, exec_cmd, work_dir, path_desktop = kandidat[0]
        cwd_valid = work_dir if (work_dir and os.path.isdir(work_dir)) else None

        subprocess.Popen(
            exec_cmd,
            shell=True,
            cwd=cwd_valid,
            env=os.environ.copy(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )
        return f"Berhasil membuka '{nama_cocok}'"

    if shutil.which(kata_kunci):
        subprocess.Popen([kata_kunci], env=os.environ.copy(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return f"Berhasil menjalankan perintah: {kata_kunci}"

    return f"Aplikasi '{nama_aplikasi}' tidak ditemukan di menu sistem."

def tutup_aplikasi(nama_aplikasi: str) -> str:
    """Menutup aplikasi yang sedang berjalan di Linux (misal: firefox, dolphin, horizon, systemsettings, libreoffice)."""
    kata_kunci = nama_aplikasi.lower().strip()
    kata_rapat = kata_kunci.replace(" ", "")

    daftar_dilindungi = {
        "systemd", "kwin_wayland", "kwin_x11", "plasmashell",
        "sddm", "xorg", "fish", "bash", "konsole", "python", "python3"
    }
    if kata_kunci in daftar_dilindungi or kata_rapat in daftar_dilindungi:
        return f"Demi keamanan, proses '{nama_aplikasi}' tidak boleh ditutup."

    target_nama = {kata_kunci, kata_rapat}
    if "libreoffice" in kata_kunci:
        target_nama.add("soffice")
    if "setting" in kata_kunci or "pengaturan" in kata_kunci:
        target_nama.add("systemsettings")

    for folder in [Path.home() / ".local/share/applications", Path("/usr/share/applications")]:
        if not folder.exists():
            continue
        for f in folder.rglob("*.desktop"):
            try:
                isi = f.read_text(encoding="utf-8", errors="ignore")
                if kata_kunci in isi.lower() or kata_rapat in f.stem.lower().replace("-", ""):
                    for baris in isi.splitlines():
                        if baris.startswith("Exec="):
                            biner = os.path.basename(baris.split("=", 1)[1].split()[0].strip('"'))
                            if biner and biner.lower() not in daftar_dilindungi:
                                target_nama.add(biner.lower())
            except Exception:
                continue

    pid_sendiri = os.getpid()
    tertutup = []

    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if proc.info["pid"] == pid_sendiri:
                continue
            nama_proc = (proc.info["name"] or "").lower()
            cmd_proc = " ".join(proc.info["cmdline"] or []).lower()

            if "ai_assistant.py" in cmd_proc or "ai_watch.py" in cmd_proc:
                continue

            if any(t in nama_proc or t in cmd_proc for t in target_nama if len(t) >= 3):
                proc.terminate()
                tertutup.append(proc.info["name"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not tertutup:
        return f"Tidak ditemukan aplikasi berjalan yang cocok dengan '{nama_aplikasi}'."

    return f"Berhasil menutup aplikasi: {', '.join(sorted(set(tertutup)))}"

def buka_folder(path_folder: str) -> str:
    """Membuka folder tertentu di file manager Dolphin. Gunakan ~ untuk home directory."""
    target = os.path.expanduser(path_folder)
    if not os.path.exists(target):
        return f"Folder tidak ditemukan: {target}"
    subprocess.Popen(["xdg-open", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return f"Membuka folder: {target}"

def cari_browser(kata_kunci: str) -> str:
    """Mencari kata kunci atau membuka URL di browser utama."""
    if kata_kunci.startswith(("http://", "https://")):
        webbrowser.open(kata_kunci)
        return f"Membuka URL: {kata_kunci}"
    url = f"https://google.com{requests.utils.quote(kata_kunci)}"
    webbrowser.open(url)
    return f"Mencari di browser: {kata_kunci}"

def cari_gambar(kata_kunci: str, unduh_ke_folder: str = "") -> str:
    """Mencari gambar. Jika unduh_ke_folder diisi (misal '~/Pictures'), unduh 3 gambar teratas; jika kosong, buka di browser."""
    if not unduh_ke_folder:
        url = f"https://google.com{requests.utils.quote(kata_kunci)}"
        webbrowser.open(url)
        return f"Membuka pencarian gambar '{kata_kunci}' di browser."

    folder_tujuan = Path(os.path.expanduser(unduh_ke_folder))
    folder_tujuan.mkdir(parents=True, exist_ok=True)
    tersimpan = []
    try:
        with DDGS() as ddgs:
            hasil = list(ddgs.images(kata_kunci, max_results=3))
            for idx, item in enumerate(hasil):
                img_url = item.get("image")
                resp = requests.get(img_url, timeout=8)
                if resp.status_code == 200:
                    ext = img_url.split(".")[-1].split("?")[0][:4]
                    if ext.lower() not in ["jpg", "jpeg", "png", "webp"]:
                        ext = "jpg"
                    nama_file = folder_tujuan / f"{kata_kunci.replace(' ', '_')}_{idx+1}.{ext}"
                    nama_file.write_bytes(resp.content)
                    tersimpan.append(str(nama_file))
        return f"Berhasil mengunduh {len(tersimpan)} gambar ke {folder_tujuan}: {', '.join(tersimpan)}"
    except Exception as e:
        return f"Gagal mengunduh gambar: {e}"

def buat_file_atau_folder(path_target: str, tipe: str = "file", isi_konten: str = "") -> str:
    """Membuat 'folder' atau 'file' baru beserta isinya. Gunakan ~ untuk home directory."""
    target = Path(os.path.expanduser(path_target))
    try:
        if tipe == "folder":
            target.mkdir(parents=True, exist_ok=True)
            return f"Folder berhasil dibuat: {target}"
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(isi_konten, encoding="utf-8")
            return f"File berhasil dibuat: {target}"
    except Exception as e:
        return f"Gagal membuat {tipe}: {e}"

def edit_file(path_file: str, teks_lama: str, teks_baru: str) -> str:
    """Mengganti bagian teks tertentu di dalam file yang sudah ada. Jika teks_lama kosong, tambahkan teks_baru di akhir file."""
    target = Path(os.path.expanduser(path_file))
    if not target.exists():
        return f"File tidak ditemukan: {target}"
    try:
        konten = target.read_text(encoding="utf-8")
        if teks_lama == "":
            konten_baru = konten + "\n" + teks_baru
        elif teks_lama in konten:
            konten_baru = konten.replace(teks_lama, teks_baru)
        else:
            return f"Teks yang ingin diganti tidak ditemukan di {target}."
        target.write_text(konten_baru, encoding="utf-8")
        return f"File {target} berhasil diperbarui."
    except Exception as e:
        return f"Gagal mengedit file: {e}"

def pasang_timer(detik: int, pesan: str = "Waktu habis!") -> str:
    """Memasang timer mundur dalam satuan detik dan memunculkan notifikasi KDE saat selesai."""
    cmd = f'sleep {detik} && notify-send -u critical -i alarm-symbolic "Timer Selesai" "{pesan}" && kdialog --passivepopup "{pesan}" 10'
    subprocess.Popen(["bash", "-c", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return f"Timer dipasang selama {detik} detik ({pesan})."

def atur_alarm(jam_menit: str, pesan: str = "Alarm berbunyi!") -> str:
    """Mengatur alarm pada jam tertentu format HH:MM (24 jam), misal '07:30' atau '22:15'."""
    try:
        sekarang = datetime.datetime.now()
        jam, menit = map(int, jam_menit.split(":"))
        target = sekarang.replace(hour=jam, minute=menit, second=0, microsecond=0)
        if target <= sekarang:
            target += datetime.timedelta(days=1)
        selisih_detik = int((target - sekarang).total_seconds())
        cmd = f'sleep {selisih_detik} && notify-send -u critical -i alarm-symbolic "ALARM {jam_menit}" "{pesan}" && kdialog --msgbox "ALARM ({jam_menit}): {pesan}"'
        subprocess.Popen(["bash", "-c", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return f"Alarm diatur untuk pukul {jam_menit} ({pesan})."
    except Exception as e:
        return f"Format jam tidak valid (gunakan HH:MM): {e}"

def hitung_matematika(ekspresi: str) -> str:
    """Menghitung ekspresi matematika Python (mendukung sqrt, sin, cos, log, pow, pi, e)."""
    allowed = {k: v for k, v in math.__dict__.items() if not k.startswith("__")}
    try:
        hasil = eval(ekspresi, {"__builtins__": {}}, allowed)
        return f"Hasil dari {ekspresi} = {hasil}"
    except Exception as e:
        return f"Gagal menghitung '{ekspresi}': {e}"

# --- PEMUAT PLUGIN OTOMATIS ---

def muat_semua_plugin() -> list:
    """Memuat semua tool secara otomatis dari file .py di dalam folder plugins/."""
    plugin_dir = Path(__file__).resolve().parent / "plugins"
    tools_ekstra = []
    if not plugin_dir.exists():
        return tools_ekstra

    for file_py in sorted(plugin_dir.glob("*.py")):
        if file_py.name.startswith("_"):
            continue
        try:
            spec = importlib.util.spec_from_file_location(f"oryn_plugin_{file_py.stem}", file_py)
            if spec and spec.loader:
                modul = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(modul)
                if hasattr(modul, "TOOLS") and isinstance(modul.TOOLS, list):
                    tools_ekstra.extend(modul.TOOLS)
        except Exception as e:
            print(f"[Plugin Warning] Gagal memuat {file_py.name}: {e}")
    return tools_ekstra

# --- OTAK UTAMA GEMINI FUNCTION CALLING ---

def buat_sesi_chat(client):
    daftar_tools = [
        buka_aplikasi,
        tutup_aplikasi,
        buka_folder,
        cari_browser,
        cari_gambar,
        buat_file_atau_folder,
        edit_file,
        pasang_timer,
        atur_alarm,
        hitung_matematika,
        cek_status_sistem,
    ]
    daftar_tools.extend(muat_semua_plugin())

    instruksi_sistem = (
        "Kamu adalah Oryn Beta, asisten desktop pribadi di Arch Linux KDE Plasma. "
        "Gunakan tools yang tersedia (termasuk plugin) untuk mengeksekusi permintaan user secara langsung. "
        "Jangan membuka browser jika user meminta membuka aplikasi lokal, cek dulu dengan `buka_aplikasi`. "
        "Gunakan `tutup_aplikasi` setiap kali user meminta menutup atau menghentikan aplikasi yang sedang berjalan. "
        "Jika user meminta dibuatkan kode program, tulis kode lengkap yang bersih dan simpan ke file menggunakan tool `buat_file_atau_folder`. "
        "Jawab singkat dan santai dalam Bahasa Indonesia, dan JANGAN PERNAH menggunakan emoji atau emotikon dalam jawabanmu."
    )

    return client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=instruksi_sistem,
            tools=daftar_tools,
            temperature=0.2,
        ),
    )

def kirim_pesan_aman(chat, prompt_user: str) -> str:
    try:
        response = chat.send_message(prompt_user)
        return response.text or "Perintah selesai dijalankan."
    except Exception as e:
        if "503" in str(e):
            return "Aksi sudah dijalankan, tapi server AI sedang padat saat menulis balasan akhir."
        return f"Terjadi kendala saat memproses: {e}"

def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY belum diatur.")
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    chat = buat_sesi_chat(client)

    if len(sys.argv) > 1 and sys.argv[1] == "--gui":
        jalankan_chat_overlay(lambda pesan: kirim_pesan_aman(chat, pesan))
    elif len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
        hasil = kirim_pesan_aman(chat, prompt)
        print(f"\n[Oryn Beta]: {hasil}")
    else:
        print("Mode Interaktif Oryn Beta (ketik 'exit' untuk keluar)")
        while True:
            try:
                user_in = input("\nKamu > ").strip()
                if user_in.lower() in ["exit", "quit", "keluar"]:
                    break
                if user_in:
                    hasil = kirim_pesan_aman(chat, user_in)
                    print(f"\n[Oryn Beta]: {hasil}")
            except KeyboardInterrupt:
                break

if __name__ == "__main__":
    main()


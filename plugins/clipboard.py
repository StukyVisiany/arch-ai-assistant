import shutil
import subprocess

def baca_clipboard() -> str:
    """Membaca teks yang sedang tersalin di clipboard sistem untuk dirangkum, diterjemahkan, atau dianalisis."""
    try:
        if shutil.which("wl-paste"):
            res = subprocess.run(["wl-paste", "--no-newline"], capture_output=True, text=True, timeout=3)
            if res.returncode == 0 and res.stdout.strip():
                return f"Isi clipboard saat ini:\n{res.stdout[:4000]}"
        if shutil.which("xclip"):
            res = subprocess.run(["xclip", "-o", "-selection", "clipboard"], capture_output=True, text=True, timeout=3)
            if res.returncode == 0 and res.stdout.strip():
                return f"Isi clipboard saat ini:\n{res.stdout[:4000]}"
        return "Clipboard kosong atau bukan berupa teks."
    except Exception as e:
        return f"Gagal membaca clipboard: {e}"

def salin_ke_clipboard(teks: str) -> str:
    """Menyalin teks atau kode hasil buatan AI langsung ke clipboard sistem agar siap di-paste user."""
    try:
        if shutil.which("wl-copy"):
            subprocess.run(["wl-copy"], input=teks, text=True, check=True)
            return "Teks berhasil disalin ke clipboard."
        if shutil.which("xclip"):
            subprocess.run(["xclip", "-i", "-selection", "clipboard"], input=teks, text=True, check=True)
            return "Teks berhasil disalin ke clipboard."
        return "Alat clipboard (wl-copy / xclip) tidak tersedia."
    except Exception as e:
        return f"Gagal menyalin ke clipboard: {e}"

TOOLS = [baca_clipboard, salin_ke_clipboard]

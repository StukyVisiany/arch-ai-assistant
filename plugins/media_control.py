import shutil
import subprocess

def atur_volume(aksi: str, nilai_persen: int = 50) -> str:
    """Mengatur volume sistem. Parameter aksi: 'set' (atur ke nilai_persen 0-100), 'mute', 'unmute', 'up', atau 'down'."""
    if not shutil.which("wpctl"):
        return "Perintah wpctl (PipeWire) tidak ditemukan."
    try:
        aksi = aksi.lower().strip()
        if aksi == "set":
            persen = max(0, min(100, int(nilai_persen)))
            subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{persen}%"], check=True)
            return f"Volume diatur ke {persen}%."
        elif aksi == "mute":
            subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1"], check=True)
            return "Suara sistem dibisukan (mute)."
        elif aksi == "unmute":
            subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"], check=True)
            return "Suara sistem diaktifkan kembali."
        elif aksi == "up":
            subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "10%+"], check=True)
            return "Volume dinaikkan 10%."
        elif aksi == "down":
            subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "10%-"], check=True)
            return "Volume diturunkan 10%."
        return "Aksi volume tidak dikenali (gunakan: set, mute, unmute, up, down)."
    except Exception as e:
        return f"Gagal mengatur volume: {e}"

def kontrol_media(perintah: str) -> str:
    """Mengontrol pemutar musik/video yang aktif (perintah: 'play-pause', 'next', 'previous', 'stop', 'status')."""
    if not shutil.which("playerctl"):
        return "Perintah playerctl tidak terpasang."
    try:
        perintah = perintah.lower().strip()
        if perintah == "status":
            res = subprocess.run(["playerctl", "metadata", "--format", "{{artist}} - {{title}} ({{status}})"], capture_output=True, text=True)
            return res.stdout.strip() or "Tidak ada media yang sedang diputar."
        subprocess.run(["playerctl", perintah], check=True)
        return f"Perintah media '{perintah}' dijalankan."
    except Exception as e:
        return f"Gagal mengontrol media: {e}"

TOOLS = [atur_volume, kontrol_media]


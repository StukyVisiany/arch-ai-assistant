import os
import re
import asyncio
import tempfile
import subprocess
import speech_recognition as sr
import edge_tts

VOICE_ID = "id-ID-GadisNeural"  # Ganti ke "id-ID-ArdiNeural" untuk suara pria
_proses_suara = None

def hentikan_suara():
    global _proses_suara
    if _proses_suara and _proses_suara.poll() is None:
        _proses_suara.terminate()
        _proses_suara = None

def bicara_tts(teks: str):
    """Membacakan balasan AI dengan suara Bahasa Indonesia natural di latar belakang."""
    global _proses_suara
    hentikan_suara()

    # Bersihkan simbol markdown (*, `, #) agar tidak ikut dibaca aneh
    teks_bersih = re.sub(r"[*`#_~]", "", teks).strip()
    if not teks_bersih:
        return

    async def _simpan_audio(path_mp3: str):
        communicate = edge_tts.Communicate(teks_bersih, VOICE_ID, rate="+25%")
        await communicate.save(path_mp3)

    try:
        fd, path_mp3 = tempfile.mkstemp(suffix=".mp3", prefix="arch_ai_tts_")
        os.close(fd)
        asyncio.run(_simpan_audio(path_mp3))

        # Putar lewat mpv lalu otomatis hapus file sementara
        cmd = f'mpv --no-video --really-quiet "{path_mp3}" ; rm -f "{path_mp3}"'
        _proses_suara = subprocess.Popen(
            ["bash", "-c", cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except Exception as e:
        print(f"[TTS Error]: {e}")

def dengarkan_mic(durasi_detik: int = 5) -> str:
    """Merekam suara dari mikrofon lewat arecord dan mengubahnya ke teks Bahasa Indonesia."""
    fd, path_wav = tempfile.mkstemp(suffix=".wav", prefix="arch_ai_stt_")
    os.close(fd)

    try:
        # Rekam audio mono 16kHz menggunakan ALSA/PipeWire bawaan Arch
        subprocess.run(
            ["arecord", "-d", str(durasi_detik), "-f", "S16_LE", "-r", "16000", "-c", "1", "-q", path_wav],
            check=True
        )
        recognizer = sr.Recognizer()
        with sr.AudioFile(path_wav) as source:
            audio_data = recognizer.record(source)
        teks = recognizer.recognize_google(audio_data, language="id-ID")
        return teks
    except sr.UnknownValueError:
        return ""
    except Exception as e:
        return f"[Error Mic: {e}]"
    finally:
        if os.path.exists(path_wav):
            os.remove(path_wav)

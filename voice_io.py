import os
import re
import asyncio
import tempfile
import subprocess
import speech_recognition as sr
import edge_tts

DEFAULT_VERMEIL_ID = "088a0f8ace2a499c8c173e373267bf34"
FALLBACK_EDGE_VOICE = "id-ID-GadisNeural"
_proses_suara = None

def hentikan_suara():
    global _proses_suara
    if _proses_suara and _proses_suara.poll() is None:
        _proses_suara.terminate()
        _proses_suara = None

def _putar_mp3(path_mp3: str):
    global _proses_suara
    cmd = f'mpv --no-video --really-quiet "{path_mp3}" ; rm -f "{path_mp3}"'
    _proses_suara = subprocess.Popen(
        ["bash", "-c", cmd],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

def bicara_tts(teks: str):
    """Membacakan teks menggunakan suara Vermeil (Fish Audio) dengan fallback otomatis ke edge-tts."""
    hentikan_suara()

    teks_bersih = re.sub(r"[*`#_~]", "", teks).strip()
    if not teks_bersih:
        return

    fish_key = os.environ.get("FISH_API_KEY")
    vermeil_id = os.environ.get("VERMEIL_VOICE_ID", DEFAULT_VERMEIL_ID)

    # 1. Coba pakai suara Vermeil via Fish Audio API (ringan di cloud)
    if fish_key and vermeil_id:
        try:
            from fish_audio_sdk import Session, TTSRequest
            fd, path_mp3 = tempfile.mkstemp(suffix=".mp3", prefix="vermeil_tts_")
            os.close(fd)

            session = Session(fish_key)
            with open(path_mp3, "wb") as f:
                for chunk in session.tts(TTSRequest(
                    reference_id=vermeil_id,
                    text=teks_bersih
                )):
                    f.write(chunk)

            _putar_mp3(path_mp3)
            return
        except Exception as e:
            print(f"[Info] Fish Audio gagal ({e}), beralih ke edge-tts...")

    # 2. Fallback otomatis ke edge-tts jika API key kosong/kuota habis
    async def _simpan_edge(path_mp3: str):
        communicate = edge_tts.Communicate(teks_bersih, FALLBACK_EDGE_VOICE, rate="+25%")
        await communicate.save(path_mp3)

    try:
        fd, path_mp3 = tempfile.mkstemp(suffix=".mp3", prefix="arch_ai_tts_")
        os.close(fd)
        asyncio.run(_simpan_edge(path_mp3))
        _putar_mp3(path_mp3)
    except Exception as e:
        print(f"[TTS Error]: {e}")

def dengarkan_mic(durasi_detik: int = 5) -> str:
    """Merekam suara dari mikrofon lewat arecord dan mengubahnya ke teks Bahasa Indonesia."""
    fd, path_wav = tempfile.mkstemp(suffix=".wav", prefix="arch_ai_stt_")
    os.close(fd)

    try:
        subprocess.run(
            ["arecord", "-d", str(durasi_detik), "-f", "S16_LE", "-r", "16000", "-c", "1", "-q", path_wav],
            check=True
        )
        recognizer = sr.Recognizer()
        with sr.AudioFile(path_wav) as source:
            audio_data = recognizer.record(source)
        return recognizer.recognize_google(audio_data, language="id-ID")
    except sr.UnknownValueError:
        return ""
    except Exception as e:
        return f"[Error Mic: {e}]"
    finally:
        if os.path.exists(path_wav):
            os.remove(path_wav)

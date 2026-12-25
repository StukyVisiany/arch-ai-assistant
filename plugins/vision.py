import os
import tempfile
import subprocess
from google import genai
from google.genai import types

def lihat_layar(pertanyaan: str = "Jelaskan apa yang sedang tampil di layar ini.") -> str:
    """Mengambil tangkapan layar saat ini dan menganalisis isi layar, teks, atau error yang terlihat."""
    fd, path_img = tempfile.mkstemp(suffix=".png", prefix="oryn_screen_")
    os.close(fd)

    try:
        # Tangkap layar aktif secara senyap menggunakan KDE Spectacle
        subprocess.run(["spectacle", "-b", "-n", "-o", path_img], check=True)
        with open(path_img, "rb") as f:
            img_bytes = f.read()

        api_key = os.environ.get("GEMINI_API_KEY")
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[
                types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                f"{pertanyaan} (Jawab ringkas dalam Bahasa Indonesia tanpa emoji)"
            ]
        )
        return response.text or "Layar berhasil dipindai, namun tidak ada deskripsi."
    except Exception as e:
        return f"Gagal membaca layar: {e}"
    finally:
        if os.path.exists(path_img):
            os.remove(path_img)

TOOLS = [lihat_layar]

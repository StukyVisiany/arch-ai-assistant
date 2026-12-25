#!/usr/bin/env python3
import os
import sys
import subprocess
from google import genai

def tampilkan_overlay(judul, isi_teks):
    tampilkan_popup(judul, isi_teks, mode_error=True)

def tampilkan_notif(judul, pesan):
    subprocess.run(["notify-send", "-u", "critical", "-i", "dialog-error", judul, pesan])

def tampilkan_overlay(judul, isi_teks):
    subprocess.run([
        "kdialog",
        "--title", judul,
        "--msgbox", isi_teks
    ])

def analisis_error(perintah, log_output):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "GEMINI_API_KEY belum diatur."

    client = genai.Client(api_key=api_key)
    baris_terakhir = "\n".join(log_output.splitlines()[-60:])

    prompt = f"""
    Kamu adalah asisten troubleshooting Arch Linux & compiler.
    User baru saja menjalankan perintah: `{perintah}`
    Proses tersebut GAGAL dengan log error terakhir berikut:

    --- LOG ERROR ---
    {baris_terakhir}
    --- END LOG ---

    Tugasmu:
    1. Jelaskan secara sangat singkat dan jelas (maksimal 2 kalimat) apa penyebab utama error/bug ini.
    2. Jika ada library, header, compiler, atau dependensi yang kurang di Arch Linux / AUR, sebutkan nama paket pastinya.
    3. Berikan 1 baris perintah terminal yang langsung bisa di-copy-paste user untuk memperbaikinya (misal: `sudo pacman -S ...` atau `yay -S ...`).
    Gunakan bahasa Indonesia yang santai, langsung ke inti, tanpa basa-basi.
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        return response.text
    except Exception as e:
        return f"Gagal menghubungi Gemini API:\n{e}"

def main():
    if len(sys.argv) < 2:
        print("Cara pakai: ai-watch <perintah_compile_atau_install>")
        sys.exit(1)

    perintah_list = sys.argv[1:]
    perintah_str = " ".join(perintah_list)
    print(f"[AI-Watch] Memantau perintah: {perintah_str}\n" + "-"*50)

    proses = subprocess.Popen(
        perintah_list,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    rekaman_log = []
    for baris in proses.stdout:
        print(baris, end="")
        rekaman_log.append(baris)

    proses.wait()

    if proses.returncode != 0:
        print("\n" + "="*50)
        print("[AI-Watch] Terdeteksi error! Menganalisis penyebab & dependensi...")
        tampilkan_notif("Compile / Install Gagal!", f"Menganalisis error pada: {perintah_str}")
        
        hasil_analisis = analisis_error(perintah_str, "".join(rekaman_log))
        tampilkan_overlay("AI Diagnosis - Error & Dependensi", hasil_analisis)
    else:
        print("\n[AI-Watch] Proses selesai tanpa error.")

if __name__ == "__main__":
    main()

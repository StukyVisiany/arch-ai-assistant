# Arch AI Assistant & Build Watcher

Asisten desktop ringan berbasis Python dan Gemini API untuk Arch Linux (KDE Plasma).

## Fitur Utama
- **ai-watch**: Pemantau compile/instalasi otomatis dengan popup diagnosis error & dependensi Arch Linux di tengah layar.
- **ai**: Asisten bahasa alami untuk membuka aplikasi KDE (.desktop), folder, browser, mengunduh gambar, membuat/mengedit file, kalkulator, alarm, dan timer.

## Instalasi Singkat
1. Pasang dependensi sistem: \`sudo pacman -S kdialog libnotify\`
2. Buat virtual environment: \`python -m venv .venv && .venv/bin/pip install -r requirements.txt\`
3. Atur API Key: \`set -Ux GEMINI_API_KEY "API_KEY_KAMU"\`

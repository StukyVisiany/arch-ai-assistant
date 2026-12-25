import sys
import re
import shutil
import subprocess
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTextEdit, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPoint
from PyQt6.QtGui import QColor
from voice_io import bicara_tts, dengarkan_mic, hentikan_suara

LIQUID_GLASS_STYLE = """
    QWidget#GlassCard {
        background-color: qlineargradient(
            spread:pad, x1:0, y1:0, x2:1, y2:1,
            stop:0 rgba(255, 255, 255, 38),
            stop:0.35 rgba(30, 34, 52, 165),
            stop:1 rgba(17, 19, 32, 195)
        );
        border-top: 1.5px solid rgba(255, 255, 255, 130);
        border-left: 1.2px solid rgba(255, 255, 255, 85);
        border-right: 1px solid rgba(255, 255, 255, 30);
        border-bottom: 1px solid rgba(255, 255, 255, 25);
        border-radius: 20px;
    }
    QLabel {
        color: #f4f7ff;
        font-family: 'Noto Sans', sans-serif;
        border: none;
        background: transparent;
    }
    QTextEdit {
        background-color: rgba(15, 18, 30, 115);
        color: #eef2ff;
        border: 1px solid rgba(255, 255, 255, 35);
        border-radius: 14px;
        padding: 12px;
        font-family: 'Noto Sans', sans-serif;
        font-size: 13px;
        selection-background-color: rgba(137, 180, 250, 120);
    }
    QLineEdit {
        background-color: rgba(255, 255, 255, 22);
        color: #ffffff;
        border: 1px solid rgba(255, 255, 255, 55);
        border-radius: 12px;
        padding: 10px 14px;
        font-size: 13px;
    }
    QLineEdit:focus {
        background-color: rgba(255, 255, 255, 32);
        border: 1.5px solid rgba(166, 227, 255, 180);
    }
    QPushButton {
        background-color: qlineargradient(
            x1:0, y1:0, x2:0, y2:1,
            stop:0 rgba(255, 255, 255, 45),
            stop:1 rgba(255, 255, 255, 18)
        );
        color: #ffffff;
        border: 1px solid rgba(255, 255, 255, 65);
        border-radius: 11px;
        padding: 8px 14px;
        font-weight: bold;
    }
    QPushButton:hover {
        background-color: rgba(166, 227, 255, 85);
        border: 1px solid rgba(255, 255, 255, 160);
    }
    QPushButton:pressed {
        background-color: rgba(166, 227, 255, 45);
    }
"""

class LiquidGlassWindow(QWidget):
    def __init__(self, lebar: int, tinggi: int, aksen_border: str = "rgba(255, 255, 255, 130)"):
        super().__init__()
        self._drag_pos: QPoint | None = None

        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(lebar, tinggi)

        screen = QApplication.primaryScreen().availableGeometry()
        self.move(
            (screen.width() - lebar) // 2,
            (screen.height() - tinggi) // 2
        )

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(14, 14, 14, 14)

        self.card = QWidget()
        self.card.setObjectName("GlassCard")
        style = LIQUID_GLASS_STYLE.replace("rgba(255, 255, 255, 130)", aksen_border)
        self.card.setStyleSheet(style)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 150))
        self.card.setGraphicsEffect(shadow)

        outer_layout.addWidget(self.card)

    def showEvent(self, event):
        super().showEvent(event)
        if shutil.which("xprop"):
            try:
                win_id = str(int(self.winId()))
                subprocess.Popen(
                    ["xprop", "-id", win_id, "-f", "_KDE_NET_WM_BLUR_BEHIND_REGION", "32c", "-set", "_KDE_NET_WM_BLUR_BEHIND_REGION", "0"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
            except Exception:
                pass

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.windowHandle()
            if handle and handle.startSystemMove():
                event.accept()
                return
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        event.accept()

class WorkerAI(QThread):
    selesai = pyqtSignal(str)

    def __init__(self, fungsi_kirim, pesan: str):
        super().__init__()
        self.fungsi_kirim = fungsi_kirim
        self.pesan = pesan

    def run(self):
        balasan = self.fungsi_kirim(self.pesan)
        self.selesai.emit(balasan)

class WorkerSTT(QThread):
    hasil_suara = pyqtSignal(str)

    def run(self):
        teks = dengarkan_mic(durasi_detik=5)
        self.hasil_suara.emit(teks)

def tampilkan_popup(judul: str, isi_teks: str, mode_error: bool = False):
    app = QApplication.instance() or QApplication(sys.argv)
    aksen = "rgba(243, 139, 168, 190)" if mode_error else "rgba(166, 227, 255, 160)"
    win = LiquidGlassWindow(640, 410, aksen)

    box = QVBoxLayout(win.card)
    box.setContentsMargins(20, 16, 20, 18)
    box.setSpacing(10)

    header_row = QHBoxLayout()
    warna_teks = "#ff9bb3" if mode_error else "#a6e3ff"
    header = QLabel(f"❖  {judul}")
    header.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {warna_teks};")
    header_row.addWidget(header)

    hint = QLabel("⠿ Geser")
    hint.setStyleSheet("font-size: 11px; color: rgba(255, 255, 255, 110);")
    hint.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    header_row.addWidget(hint)
    box.addLayout(header_row)

    area = QTextEdit()
    area.setReadOnly(True)
    area.setPlainText(isi_teks)
    box.addWidget(area)

    btn_row = QHBoxLayout()
    match_cmd = re.search(r"`([^`]+)`", isi_teks)
    if match_cmd:
        cmd_saran = match_cmd.group(1)
        copy_btn = QPushButton(f"Salin: {cmd_saran[:32]}...")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(cmd_saran))
        btn_row.addWidget(copy_btn)

    close_btn = QPushButton("Tutup (Esc)")
    close_btn.clicked.connect(app.quit)
    btn_row.addWidget(close_btn)
    box.addLayout(btn_row)

    win.keyPressEvent = lambda e: app.quit() if e.key() == Qt.Key.Key_Escape else None
    win.show()
    app.exec()

def jalankan_chat_overlay(fungsi_kirim):
    app = QApplication.instance() or QApplication(sys.argv)
    win = LiquidGlassWindow(640, 470, "rgba(166, 227, 255, 160)")

    box = QVBoxLayout(win.card)
    box.setContentsMargins(18, 14, 18, 16)
    box.setSpacing(10)

    # Top bar
    top_bar = QHBoxLayout()
    title = QLabel("✦  Oryn Beta")
    title.setStyleSheet("font-size: 15px; font-weight: bold; color: #bde6ff;")
    top_bar.addWidget(title)

    drag_hint = QLabel("⠿ Geser")
    drag_hint.setStyleSheet("font-size: 11px; color: rgba(255, 255, 255, 110);")
    drag_hint.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    top_bar.addWidget(drag_hint)

    # Tombol toggle TTS (Suara AI)
    state = {"worker": None, "stt_worker": None, "tts_aktif": True}
    tts_btn = QPushButton("🔊 Suara: ON")
    tts_btn.setFixedWidth(105)

    def toggle_tts():
        state["tts_aktif"] = not state["tts_aktif"]
        if state["tts_aktif"]:
            tts_btn.setText("🔊 Suara: ON")
        else:
            tts_btn.setText("🔇 Suara: OFF")
            hentikan_suara()

    tts_btn.clicked.connect(toggle_tts)
    top_bar.addWidget(tts_btn)

    close_btn = QPushButton("✕")
    close_btn.setFixedWidth(36)
    close_btn.clicked.connect(lambda: (hentikan_suara(), app.quit()))
    top_bar.addWidget(close_btn)
    box.addLayout(top_bar)

    # Riwayat chat
    chat_box = QTextEdit()
    chat_box.setReadOnly(True)
    chat_box.append("<span style='color:rgba(230,240,255,160);'><i>Siap membantu! Ketik pesan atau klik tombol 🎙️ untuk bicara...</i></span>")
    box.addWidget(chat_box)

    # Input bar + tombol mikrofon
    input_row = QHBoxLayout()
    entry = QLineEdit()
    entry.setPlaceholderText("Tulis perintah atau tekan 🎙️... (Esc tutup)")

    mic_btn = QPushButton("🎙️")
    mic_btn.setFixedWidth(44)
    mic_btn.setToolTip("Bicara selama 5 detik (Speech-to-Text)")

    send_btn = QPushButton("Kirim")

    input_row.addWidget(entry)
    input_row.addWidget(mic_btn)
    input_row.addWidget(send_btn)
    box.addLayout(input_row)

    def terima_balasan(teks: str):
        chat_box.append(f"<p style='color:#a6f7c8;'><b>AI:</b> {teks.replace(chr(10), '<br>')}</p>")
        if state["tts_aktif"]:
            bicara_tts(teks)
        entry.setEnabled(True)
        send_btn.setEnabled(True)
        mic_btn.setEnabled(True)
        entry.setFocus()

    def kirim_pesan(teks_custom: str = None):
        teks = teks_custom if teks_custom is not None else entry.text().strip()
        if not teks or not entry.isEnabled():
            return
        if teks.lower() in ["exit", "quit", "keluar", "tutup"]:
            hentikan_suara()
            app.quit()
            return

        chat_box.append(f"<p style='color:#93d5ff;'><b>Kamu:</b> {teks}</p>")
        entry.clear()
        entry.setEnabled(False)
        send_btn.setEnabled(False)
        mic_btn.setEnabled(False)

        worker = WorkerAI(fungsi_kirim, teks)
        worker.selesai.connect(terima_balasan)
        state["worker"] = worker
        worker.start()

    def mulai_rekam_suara():
        if not mic_btn.isEnabled():
            return
        hentikan_suara()
        mic_btn.setText("🔴")
        mic_btn.setEnabled(False)
        entry.setPlaceholderText("Mendengarkan selama 5 detik... Silakan bicara!")

        def selesai_rekam(teks_suara: str):
            mic_btn.setText("🎙️")
            mic_btn.setEnabled(True)
            entry.setPlaceholderText("Tulis perintah atau tekan 🎙️... (Esc tutup)")
            if teks_suara.startswith("[Error Mic:"):
                chat_box.append(f"<p style='color:#f38ba8;'><i>{teks_suara}</i></p>")
            elif teks_suara:
                kirim_pesan(teks_suara)
            else:
                chat_box.append("<p style='color:#fab387;'><i>Suara tidak terdengar jelas, coba ulangi.</i></p>")

        stt = WorkerSTT()
        stt.hasil_suara.connect(selesai_rekam)
        state["stt_worker"] = stt
        stt.start()

    entry.returnPressed.connect(lambda: kirim_pesan())
    send_btn.clicked.connect(lambda: kirim_pesan())
    mic_btn.clicked.connect(mulai_rekam_suara)
    win.keyPressEvent = lambda e: (hentikan_suara(), app.quit()) if e.key() == Qt.Key.Key_Escape else None

    win.show()
    entry.setFocus()
    app.exec()

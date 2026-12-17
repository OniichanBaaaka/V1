import sys
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
os.environ['PYTHONPATH'] = str(ROOT / 'app')

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)

from typography import install_ui_font
install_ui_font(app)

from desktop import DesktopPet
from i18n import set_language

out_dir = Path(r"C:\Users\dvu56\.gemini\antigravity-ide\brain\2383d348-970c-4580-9227-71505a7c93a1")
out_dir.mkdir(parents=True, exist_ok=True)

pet = DesktopPet(monitor=False)

def test_vi():
    set_language('vi')
    pet.open_settings()
    QTimer.singleShot(400, capture_vi)

def capture_vi():
    pet.bubble.grab().save(str(out_dir / "settings_vi.png"))
    print("Captured settings_vi.png")
    test_en()

def test_en():
    assert pet.settings_dialog is not None
    pet.settings_dialog.fields['language'].setCurrentIndex(1) # en
    pet.settings_dialog.apply()
    QTimer.singleShot(400, capture_en)

def capture_en():
    pet.bubble.grab().save(str(out_dir / "settings_en.png"))
    print("Captured settings_en.png")
    test_zh()

def test_zh():
    assert pet.settings_dialog is not None
    pet.settings_dialog.fields['language'].setCurrentIndex(2) # zh
    pet.settings_dialog.apply()
    QTimer.singleShot(400, capture_zh)

def capture_zh():
    pet.bubble.grab().save(str(out_dir / "settings_zh.png"))
    print("Captured settings_zh.png")
    pet.close()
    app.quit()

QTimer.singleShot(500, test_vi)
sys.exit(app.exec())

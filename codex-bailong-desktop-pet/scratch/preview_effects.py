import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / 'app'
for p in (str(APP_DIR), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QImage, QPainter, QColor, QGuiApplication

from app.pet_effects import PetEffectsManager

app = QGuiApplication.instance() or QGuiApplication(sys.argv)

# Create a 256x256 test image with a dark desktop-like background
img = QImage(256, 256, QImage.Format.Format_ARGB32_Premultiplied)
img.fill(QColor(30, 30, 36, 255))
painter = QPainter(img)
painter.setRenderHint(QPainter.RenderHint.Antialiasing)

effects = PetEffectsManager()
effects.set_thinking(True)
effects.spawn_hearts()

# Render aura & emotions onto canvas
rect = QRectF(0, 0, 256, 256)
effects.render_aura(painter, rect)
# Draw mock character silhouette
painter.setBrush(QColor(220, 220, 240, 200))
painter.setPen(Qt.PenStyle.NoPen)
painter.drawRoundedRect(QRectF(40, 40, 176, 190), 30, 30)

effects.render_emotions(painter, rect)
painter.end()

out_path = Path('scratch/test_effect_current.png')
img.save(str(out_path))
print('Saved test effect to', out_path)

# 2. Preview flight effect (wind streaks & wing stardust during drag)
img_flight = QImage(256, 256, QImage.Format.Format_ARGB32_Premultiplied)
img_flight.fill(QColor(24, 24, 32, 255))
painter_flight = QPainter(img_flight)
painter_flight.setRenderHint(QPainter.RenderHint.Antialiasing)

flight_effects = PetEffectsManager()
# Emit trails simulating dragging diagonally upwards to the right
flight_effects.emit_flight_trail(rect, vx=160.0, vy=-80.0)

# Draw character mock silhouette
painter_flight.setBrush(QColor(180, 180, 210, 220))
painter_flight.setPen(Qt.PenStyle.NoPen)
painter_flight.drawRoundedRect(QRectF(64, 50, 128, 160), 24, 24)

# Draw glowing wings & wind streamlines on top
flight_effects.render_flight_trails(painter_flight, rect)
painter_flight.end()

out_flight = Path('scratch/test_flight_effect.png')
img_flight.save(str(out_flight))
print('Saved flight test effect to', out_flight)

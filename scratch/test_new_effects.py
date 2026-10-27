import sys
sys.path.insert(0, 'app')
import math, time, random
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QImage, QPainter, QColor, QRadialGradient, QFont, QFontMetrics, QPen, QGuiApplication

app = QGuiApplication.instance() or QGuiApplication(sys.argv)

class MockParticle:
    def __init__(self, symbol, x, y, birth_dt=0.0):
        self.symbol = symbol
        self.x = x
        self.y = y
        self.birth = time.monotonic() - birth_dt
        self.lifetime = 1.8
        self.scale = 1.0

def render_preview():
    img = QImage(256, 256, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor(25, 25, 32, 255))
    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

    target_rect = QRectF(0, 0, 256, 256)
    center = target_rect.center()

    # --- 1. Aura ---
    phase = 0.7
    radius = 115 + 15 * phase
    gradient = QRadialGradient(center, radius)
    gradient.setColorAt(0.0, QColor(216, 180, 254, 180))
    gradient.setColorAt(0.40, QColor(147, 197, 253, 150))
    gradient.setColorAt(0.70, QColor(103, 232, 249, 120))
    gradient.setColorAt(0.92, QColor(165, 243, 252, 40))
    gradient.setColorAt(1.0, QColor(165, 243, 252, 0))

    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(gradient)
    painter.drawEllipse(center, radius, radius)

    # Halo pulse ring
    ring_r = radius * 0.82
    painter.setPen(QPen(QColor(220, 200, 255, 140), 2.0))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(center, ring_r, ring_r)
    painter.restore()

    # --- Real character sprite (Bé Long) ---
    real_webp = Path('outputs/白龙桌宠素材/quality-v1/idle.webp')
    if real_webp.exists():
        from PySide6.QtGui import QPixmap
        pix = QPixmap(str(real_webp))
        target = QRectF(0, 0, 256, 256)
        painter.drawPixmap(target, pix, QRectF(pix.rect()))
    else:
        painter.setBrush(QColor(230, 230, 245, 240))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(45, 45, 166, 185), 35, 35)

    # --- 2. Floating Emotion Badges ---
    emojis = [('💭', 105, 35), ('✨', 155, 25), ('💖', 70, 48)]
    font = QFont('Segoe UI Emoji')
    font.setPointSize(14)
    font.setBold(True)
    painter.setFont(font)

    for sym, px, py in emojis:
        painter.save()
        # Drop shadow
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 70))
        painter.drawEllipse(QPointF(px, py + 2), 16, 16)

        # Frosted glass badge circle
        badge_grad = QRadialGradient(QPointF(px, py), 16)
        badge_grad.setColorAt(0.0, QColor(255, 255, 255, 250))
        badge_grad.setColorAt(1.0, QColor(240, 235, 255, 230))
        painter.setBrush(badge_grad)
        painter.setPen(QPen(QColor(210, 190, 240, 220), 1.5))
        painter.drawEllipse(QPointF(px, py), 16, 16)

        # Emoji text
        fm = QFontMetrics(font)
        tw = fm.horizontalAdvance(sym)
        th = fm.height()
        painter.setPen(QColor(30, 25, 40, 255))
        painter.drawText(QPointF(px - tw / 2.0, py + th * 0.32), sym)
        painter.restore()

    painter.end()
    out = Path('scratch/test_new_effect_preview.png')
    img.save(str(out))
    print('Generated new effect preview:', out)

render_preview()

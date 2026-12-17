"""Visual effects for Bé Long: pulsing thinking aura and floating emotion icons."""
import math
import random
import time
from PySide6.QtCore import Qt, QRectF, QPointF, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QRadialGradient, QFontMetrics, QPen

class EmotionParticle:
    def __init__(self, symbol, center_x=128.0, head_y=55.0, lifetime=2.0, scale=1.0, color=None):
        self.symbol = symbol
        self.birth = time.monotonic()
        self.lifetime = lifetime
        self.base_scale = scale
        self.color = color
        # Start position around character forehead/horns
        self.x = center_x + random.uniform(-30.0, 30.0)
        self.y = head_y + random.uniform(-6.0, 6.0)
        # Gentle floating upward movement and slight horizontal drift
        self.vx = random.uniform(-4.0, 4.0)
        self.vy = random.uniform(-14.0, -22.0)
        self.wobble_freq = random.uniform(2.5, 4.0)
        self.wobble_amp = random.uniform(3.0, 6.0)

    def progress(self, now):
        return min(1.0, max(0.0, (now - self.birth) / self.lifetime))

    def is_alive(self, now):
        return (now - self.birth) < self.lifetime

    def current_state(self, now, bounds_w=256.0, bounds_h=256.0):
        t = self.progress(now)
        dt = now - self.birth
        raw_x = self.x + self.vx * dt + math.sin(dt * self.wobble_freq) * self.wobble_amp
        raw_y = self.y + self.vy * dt

        # Strictly clamp within the widget boundary so it NEVER gets clipped by window edges
        cur_x = max(20.0, min(bounds_w - 20.0, raw_x))
        cur_y = max(16.0, min(bounds_h - 25.0, raw_y))

        # Scale animation: pop in delightfully, hold, then gently shrink at end
        if t < 0.15:
            scale = self.base_scale * (0.3 + 0.85 * (t / 0.15))
        elif t < 0.25:
            scale = self.base_scale * (1.15 - 0.15 * ((t - 0.15) / 0.10))
        elif t > 0.75:
            scale = self.base_scale * (1.0 - 0.3 * ((t - 0.75) / 0.25))
        else:
            scale = self.base_scale

        # Alpha: fast fade-in, steady, soft fade-out
        if t < 0.10:
            alpha = int(255 * (t / 0.10))
        elif t > 0.70:
            alpha = int(255 * (1.0 - (t - 0.70) / 0.30))
        else:
            alpha = 255

        return cur_x, cur_y, max(0.1, scale), max(0, min(255, alpha))


class FlightWindStreak:
    """Aerodynamic wind stream trailing behind wings during flight/dragging."""
    def __init__(self, start_x: float, start_y: float, vx: float, vy: float, is_left: bool = True):
        self.birth = time.monotonic()
        self.lifetime = random.uniform(0.35, 0.55)
        self.x = start_x + random.uniform(-4.0, 4.0)
        self.y = start_y + random.uniform(-4.0, 4.0)
        # Wind flows opposite to drag velocity plus downward wingbeat downwash
        drift_x = -vx * 0.04 + (random.uniform(-18.0, -8.0) if is_left else random.uniform(8.0, 18.0))
        drift_y = -vy * 0.04 + random.uniform(18.0, 34.0)
        self.vx = drift_x
        self.vy = drift_y
        self.length = random.uniform(28.0, 48.0)
        self.angle = math.atan2(self.vy, self.vx)
        self.curve_sign = -1.0 if is_left else 1.0
        self.curve_amp = random.uniform(6.0, 14.0)
        self.alpha_peak = random.randint(190, 245)
        self.color = random.choice([
            QColor(220, 240, 255),  # Luminous celestial white
            QColor(180, 230, 255),  # Soft glowing cyan
            QColor(235, 215, 255),  # Dragon lavender
        ])

    def is_alive(self, now: float) -> bool:
        return (now - self.birth) < self.lifetime

    def render(self, painter: QPainter, now: float):
        dt = now - self.birth
        progress = min(1.0, max(0.0, dt / self.lifetime))
        if progress < 0.2:
            alpha = int(self.alpha_peak * (0.45 + 0.55 * (progress / 0.2)))
        else:
            alpha = int(self.alpha_peak * (1.0 - (progress - 0.2) / 0.8))

        cur_x = self.x + self.vx * dt
        cur_y = self.y + self.vy * dt

        tail_len = self.length * (1.0 - progress * 0.45)
        tail_x = cur_x - math.cos(self.angle) * tail_len
        tail_y = cur_y - math.sin(self.angle) * tail_len

        # Curved control point for aerodynamic wind contour
        mid_x = (cur_x + tail_x) / 2.0 - math.sin(self.angle) * self.curve_amp * self.curve_sign
        mid_y = (cur_y + tail_y) / 2.0 + math.cos(self.angle) * self.curve_amp * self.curve_sign

        from PySide6.QtGui import QPainterPath
        path = QPainterPath()
        path.moveTo(QPointF(cur_x, cur_y))
        path.quadTo(QPointF(mid_x, mid_y), QPointF(tail_x, tail_y))

        c = QColor(self.color)
        c.setAlpha(max(0, min(255, alpha)))
        pen = QPen(c, max(1.2, 2.8 * (1.0 - progress)))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.strokePath(path, pen)


class FlightSparkleMote:
    """Luminous dragon stardust drifting from wing tips."""
    def __init__(self, x: float, y: float, vx: float, vy: float):
        self.birth = time.monotonic()
        self.lifetime = random.uniform(0.40, 0.75)
        self.x = x + random.uniform(-6.0, 6.0)
        self.y = y + random.uniform(-4.0, 4.0)
        self.vx = -vx * 0.02 + random.uniform(-12.0, 12.0)
        self.vy = -vy * 0.02 + random.uniform(10.0, 26.0)
        self.radius = random.uniform(2.0, 3.8)
        self.color = random.choice([
            QColor(255, 255, 255),
            QColor(205, 245, 255),
            QColor(245, 225, 255),
        ])

    def is_alive(self, now: float) -> bool:
        return (now - self.birth) < self.lifetime

    def render(self, painter: QPainter, now: float):
        dt = now - self.birth
        progress = min(1.0, max(0.0, dt / self.lifetime))
        alpha = int(230 * (1.0 - progress))
        cur_x = self.x + self.vx * dt
        cur_y = self.y + self.vy * dt
        r = self.radius * (1.0 - progress * 0.5)

        c = QColor(self.color)
        c.setAlpha(max(0, min(255, alpha)))
        painter.setBrush(c)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(cur_x, cur_y), r, r)


class PetEffectsManager:
    def __init__(self, pet=None):
        self.pet = pet
        self.thinking = False
        self.particles = []
        self.flight_particles = []
        self._last_flight_emit = 0.0
        self._last_thinking_spawn = 0.0
        self._timer = None
        if self.pet:
            try:
                self._timer = QTimer(self.pet)
                self._timer.setInterval(16)
                self._timer.timeout.connect(self._on_tick)
            except Exception:
                self._timer = None

    def _start_timer_if_needed(self):
        if self._timer and not self._timer.isActive():
            self._timer.start(16)
        if self.pet:
            self.pet.update()

    def _on_tick(self):
        self.update()
        if self.pet:
            self.pet.update()
        if not self.has_active_effects() and self._timer and self._timer.isActive():
            self._timer.stop()

    def set_thinking(self, active: bool):
        was_thinking = self.thinking
        self.thinking = bool(active)
        if self.thinking and not was_thinking:
            self.spawn_thinking()
            self._start_timer_if_needed()
        elif not self.thinking and was_thinking:
            self.spawn_sparkles()
            self._start_timer_if_needed()

    def spawn_thinking(self):
        # Spawn thought bubble or lightbulb above character's head
        icon = random.choice(['💭', '💡'])
        cx = self.pet.width() / 2.0 if self.pet else 128.0
        head_y = 52.0
        self.particles.append(EmotionParticle(icon, center_x=cx, head_y=head_y, lifetime=2.2, scale=1.1))
        self._last_thinking_spawn = time.monotonic()
        self._start_timer_if_needed()

    def spawn_sparkles(self):
        # Spawn celebratory stars
        cx = self.pet.width() / 2.0 if self.pet else 128.0
        head_y = 48.0
        for i in range(3):
            p = EmotionParticle('✨', center_x=cx + (i - 1) * 26, head_y=head_y + random.uniform(-6, 6), lifetime=1.7, scale=1.1)
            p.birth = time.monotonic() + i * 0.1
            self.particles.append(p)
        self._start_timer_if_needed()

    def spawn_hearts(self, count: int = 1):
        # Spawn 1 emotion icon per click without deleting existing floating icons
        now = time.monotonic()
        self.particles = [p for p in self.particles if p.is_alive(now)]
        if len(self.particles) > 8:
            self.particles = self.particles[-8:]
        icons = ['💖', '🎵', '✨', '💕']
        cx = self.pet.width() / 2.0 if self.pet else 128.0
        head_y = 50.0
        for _ in range(count):
            icon = random.choice(icons)
            p = EmotionParticle(icon, center_x=cx + random.uniform(-16, 16), head_y=head_y + random.uniform(-4, 4), lifetime=1.8, scale=1.1)
            self.particles.append(p)
        self._start_timer_if_needed()

    def emit_flight_trail(self, target_rect: QRectF, vx: float, vy: float):
        """Emit aerodynamic wind streaks and dragon sparkles from wing tips during dragging/flying."""
        now = time.monotonic()
        speed = math.hypot(vx, vy)
        interval = 0.035 if speed > 80.0 else 0.065
        if now - self._last_flight_emit < interval:
            return
        self._last_flight_emit = now

        tw = target_rect.width()
        th = target_rect.height()
        tx = target_rect.x()
        ty = target_rect.y()

        # Wing positions matching Bé Long's dragon wings:
        # Left wing: tip (0.18, 0.68) and upper joint (0.28, 0.50)
        lw_tip_x = tx + tw * 0.18; lw_tip_y = ty + th * 0.68
        lw_top_x = tx + tw * 0.28; lw_top_y = ty + th * 0.50

        # Right wing: tip (0.86, 0.72) and upper joint (0.72, 0.48)
        rw_tip_x = tx + tw * 0.86; rw_tip_y = ty + th * 0.72
        rw_top_x = tx + tw * 0.72; rw_top_y = ty + th * 0.48

        # Left wing wind streams & sparkles
        self.flight_particles.append(FlightWindStreak(lw_tip_x, lw_tip_y, vx, vy, is_left=True))
        self.flight_particles.append(FlightSparkleMote(lw_tip_x, lw_tip_y, vx, vy))
        if speed > 70.0 or random.random() < 0.45:
            self.flight_particles.append(FlightWindStreak(lw_top_x, lw_top_y, vx, vy, is_left=True))

        # Right wing wind streams & sparkles
        self.flight_particles.append(FlightWindStreak(rw_tip_x, rw_tip_y, vx, vy, is_left=False))
        self.flight_particles.append(FlightSparkleMote(rw_tip_x, rw_tip_y, vx, vy))
        if speed > 70.0 or random.random() < 0.45:
            self.flight_particles.append(FlightWindStreak(rw_top_x, rw_top_y, vx, vy, is_left=False))

        if len(self.flight_particles) > 48:
            self.flight_particles = self.flight_particles[-48:]
        self._start_timer_if_needed()

    def render_flight_trails(self, painter: QPainter, target_rect: QRectF):
        """Draw wind streaks and dragon stardust from flying wings."""
        if not self.flight_particles:
            return
        now = time.monotonic()
        alive = []
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for p in self.flight_particles:
            if p.is_alive(now):
                alive.append(p)
                p.render(painter, now)
        painter.restore()
        self.flight_particles = alive

    def stop_flight(self):
        """Called when drag ends; let existing flight particles dissipate naturally."""
        pass

    def has_active_effects(self) -> bool:
        now = time.monotonic()
        self.particles = [p for p in self.particles if p.is_alive(now)]
        self.flight_particles = [p for p in self.flight_particles if p.is_alive(now)]
        return self.thinking or len(self.particles) > 0 or len(self.flight_particles) > 0

    def update(self):
        now = time.monotonic()
        self.particles = [p for p in self.particles if p.is_alive(now)]
        self.flight_particles = [p for p in self.flight_particles if p.is_alive(now)]
        # While thinking, periodically spawn another thought bubble every ~2.2s
        if self.thinking and (now - self._last_thinking_spawn > 2.2):
            self.spawn_thinking()

    def render_aura(self, painter: QPainter, target_rect: QRectF):
        if not self.thinking:
            return
        now = time.monotonic()
        # Smooth breathing pulsation
        phase = (math.sin(now * 3.4) + 1.0) / 2.0  # 0.0 to 1.0
        center = QPointF(target_rect.center().x(), target_rect.center().y() + 6)
        radius = 112.0 + 16.0 * phase

        # Multi-stop luminous pastel glow
        gradient = QRadialGradient(center, radius)
        # Inner aura: warm lavender glow
        gradient.setColorAt(0.0, QColor(216, 180, 254, int(160 + 50 * phase)))
        # Mid aura: soft celestial blue
        gradient.setColorAt(0.38, QColor(147, 197, 253, int(130 + 40 * phase)))
        # Radiant rim: glowing cyan
        gradient.setColorAt(0.68, QColor(103, 232, 249, int(110 + 35 * phase)))
        # Outer soft fade
        gradient.setColorAt(0.90, QColor(165, 243, 252, int(40 + 20 * phase)))
        gradient.setColorAt(1.0, QColor(165, 243, 252, 0))

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawEllipse(center, radius, radius)

        # Concentric glowing halo ripple ring
        ring_r = radius * 0.82
        painter.setPen(QPen(QColor(220, 200, 255, int(90 + 70 * phase)), 2.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(center, ring_r, ring_r)
        painter.restore()

    def render_emotions(self, painter: QPainter, target_rect: QRectF):
        now = time.monotonic()
        alive = []
        bounds_w = target_rect.width()
        bounds_h = target_rect.height()

        font = QFont('Segoe UI Emoji')
        font.setBold(True)

        for p in self.particles:
            if not p.is_alive(now):
                continue
            alive.append(p)
            if now < p.birth:
                continue

            pos_x, pos_y, scale, alpha = p.current_state(now, bounds_w, bounds_h)
            badge_r = 16.0 * scale

            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

            # 1. Subtle drop shadow
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, int(alpha * 0.26)))
            painter.drawEllipse(QPointF(pos_x, pos_y + 2.0), badge_r, badge_r)

            # 2. Frosted glass badge circle with gradient
            badge_grad = QRadialGradient(QPointF(pos_x, pos_y), badge_r)
            badge_grad.setColorAt(0.0, QColor(255, 255, 255, int(alpha * 0.98)))
            badge_grad.setColorAt(1.0, QColor(245, 240, 255, int(alpha * 0.92)))
            painter.setBrush(badge_grad)
            painter.setPen(QPen(QColor(215, 195, 245, int(alpha * 0.92)), 1.5))
            painter.drawEllipse(QPointF(pos_x, pos_y), badge_r, badge_r)

            # 3. Emoji symbol in center
            font_size = max(9, int(14 * scale))
            font.setPointSize(font_size)
            painter.setFont(font)
            fm = QFontMetrics(font)
            tw = fm.horizontalAdvance(p.symbol)
            th = fm.height()
            draw_x = pos_x - tw / 2.0
            draw_y = pos_y + th * 0.32

            painter.setPen(QColor(30, 25, 40, alpha))
            painter.drawText(QPointF(draw_x, draw_y), p.symbol)
            painter.restore()

        self.particles = alive

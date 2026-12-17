import time
import unittest
from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QWidget
from pet_effects import PetEffectsManager, EmotionParticle

APP = QApplication.instance() or QApplication([])

class TestPetEffects(unittest.TestCase):
    def setUp(self):
        self.widget = QWidget()
        self.effects = PetEffectsManager(self.widget)

    def tearDown(self):
        self.widget.deleteLater()

    def test_initial_state_idle(self):
        self.assertFalse(self.effects.thinking)
        self.assertFalse(self.effects.has_active_effects())
        self.assertEqual(len(self.effects.particles), 0)

    def test_set_thinking_triggers_aura_and_thought_bubble(self):
        self.effects.set_thinking(True)
        self.assertTrue(self.effects.thinking)
        self.assertTrue(self.effects.has_active_effects())
        self.assertGreaterEqual(len(self.effects.particles), 1)
        self.assertIn(self.effects.particles[0].symbol, ['💭', '💡'])

    def test_finish_thinking_triggers_sparkles(self):
        self.effects.set_thinking(True)
        count_before = len(self.effects.particles)
        self.effects.set_thinking(False)
        self.assertFalse(self.effects.thinking)
        self.assertGreater(len(self.effects.particles), count_before)
        symbols = [p.symbol for p in self.effects.particles]
        self.assertIn('✨', symbols)

    def test_spawn_hearts_for_petting(self):
        self.effects.spawn_hearts()
        self.assertTrue(self.effects.has_active_effects())
        symbols = [p.symbol for p in self.effects.particles]
        self.assertTrue(any(s in ['💖', '🎵', '✨', '💕'] for s in symbols))
        self.assertEqual(len(self.effects.particles), 1)

        # Continuous clicks should spawn 1 icon each without immediately deleting previous ones
        self.effects.spawn_hearts()
        self.assertEqual(len(self.effects.particles), 2)

    def test_render_aura_and_emotions_without_crash(self):
        pixmap = QPixmap(300, 300)
        painter = QPainter(pixmap)
        target = QRectF(50, 50, 200, 200)

        self.effects.set_thinking(True)
        self.effects.spawn_hearts()

        # Render aura and emotions
        self.effects.render_aura(painter, target)
        self.effects.render_emotions(painter, target)
        painter.end()

        self.effects.set_thinking(False)
        for p in self.effects.particles:
            p.birth = time.monotonic() - 10.0
        self.effects.update()
        self.assertFalse(self.effects.has_active_effects())

    def test_effects_timer_activation_and_idle(self):
        self.assertFalse(self.effects.has_active_effects())
        if self.effects._timer:
            self.assertFalse(self.effects._timer.isActive())

        # When hearts are spawned, timer activates
        self.effects.spawn_hearts()
        self.assertTrue(self.effects.has_active_effects())
        if self.effects._timer:
            self.assertTrue(self.effects._timer.isActive())

        # When particles expire, timer stops
        for p in self.effects.particles:
            p.birth = time.monotonic() - 10.0
        self.effects._on_tick()
        self.assertFalse(self.effects.has_active_effects())
        if self.effects._timer:
            self.assertFalse(self.effects._timer.isActive())

    def test_flight_trails_emission_and_rendering(self):
        target = QRectF(20, 20, 200, 200)
        self.assertFalse(self.effects.has_active_effects())
        self.effects.emit_flight_trail(target, vx=150.0, vy=-50.0)
        self.assertTrue(self.effects.has_active_effects())
        self.assertGreaterEqual(len(self.effects.flight_particles), 4)

        pixmap = QPixmap(256, 256)
        painter = QPainter(pixmap)
        self.effects.render_flight_trails(painter, target)
        painter.end()

        # Check expiration
        for p in self.effects.flight_particles:
            p.birth = time.monotonic() - 10.0
        self.effects._on_tick()
        self.assertFalse(self.effects.has_active_effects())

if __name__ == '__main__':
    unittest.main()

"""Tests for startup_animation_link module."""
import os
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
import tempfile
import startup_animation_link as sal

class TestStartupAnimationLink(unittest.TestCase):
    def test_sync_settings_read_write(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            with patch.object(sal, 'get_startup_animation_dir', return_value=tmp_path):
                # Initial read when no file exists
                initial = sal.read_sync_settings()
                self.assertFalse(initial.get('syncDesktopPet'))
                self.assertFalse(initial.get('syncStartupAnimation'))

                # Write settings
                ok = sal.write_sync_settings({'syncStartupAnimation': True, 'syncDesktopPet': True})
                self.assertTrue(ok)

                # Re-read
                updated = sal.read_sync_settings()
                self.assertTrue(updated.get('syncStartupAnimation'))
                self.assertTrue(updated.get('syncDesktopPet'))

                # Verify JS file created as well
                js_file = tmp_path / 'sync-settings.js'
                self.assertTrue(js_file.is_file())
                js_content = js_file.read_text(encoding='utf-8')
                self.assertIn('syncStartupAnimation', js_content)

    def test_launch_guards(self):
        # 1. When already running, should return False
        with patch.object(sal, 'is_startup_animation_running', return_value=True):
            self.assertFalse(sal.launch_startup_animation_smoothly())

        # 2. When not running and executable exists, should spawn with correct flags
        with patch.object(sal, 'is_startup_animation_running', return_value=False):
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                vbs = tmp_path / "Khởi động Codex.vbs"
                vbs.write_text("Dim s\n", encoding="utf-8")
                with patch.object(sal, 'get_startup_animation_dir', return_value=tmp_path):
                    with patch('subprocess.Popen') as mock_popen:
                        res = sal.launch_startup_animation_smoothly()
                        self.assertTrue(res)
                        self.assertTrue(mock_popen.called)
                        args, kwargs = mock_popen.call_args
                        # Verify creationflags contains DETACHED/NO_WINDOW and BELOW_NORMAL_PRIORITY
                        self.assertEqual(kwargs['creationflags'], 0x08000000 | 0x00004000)
                        # Verify anti-loop flag in env
                        self.assertEqual(kwargs['env']['CODEX_LAUNCHED_FROM_PET'], '1')
                        # Verify command arguments
                        self.assertIn('--from-desktop-pet', args[0])

if __name__ == '__main__':
    unittest.main()

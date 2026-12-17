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
        # 1. When animation already running, should return False
        with patch.object(sal, 'is_startup_animation_running', return_value=True):
            self.assertFalse(sal.launch_startup_animation_smoothly())

        # 2. When animation not running and executable exists, should spawn with correct flags
        with patch.object(sal, 'is_startup_animation_running', return_value=False):
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                vbs = tmp_path / "Khoi dong Codex.vbs"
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

    def test_launch_startup_animation_direct(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            vbs = tmp_path / "Khoi dong Codex.vbs"
            vbs.write_text("Dim s\n", encoding="utf-8")
            with patch.object(sal, 'get_startup_animation_dir', return_value=tmp_path):
                with patch('subprocess.Popen') as mock_popen:
                    res = sal.launch_startup_animation()
                    self.assertTrue(res)
                    self.assertTrue(mock_popen.called)
                    args, kwargs = mock_popen.call_args
                    self.assertNotIn('--from-desktop-pet', args[0])

    def test_launch_startup_animation_from_pet(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            vbs = tmp_path / "Khoi dong Codex.vbs"
            vbs.write_text("Dim s\n", encoding="utf-8")
            with patch.object(sal, 'get_startup_animation_dir', return_value=tmp_path):
                with patch('subprocess.Popen') as mock_popen:
                    res = sal.launch_startup_animation(from_pet=True)
                    self.assertTrue(res)
                    self.assertTrue(mock_popen.called)
                    args, kwargs = mock_popen.call_args
                    self.assertIn('--from-desktop-pet', args[0])
                    self.assertEqual(kwargs['env']['CODEX_LAUNCHED_FROM_PET'], '1')

    def test_is_codex_or_chatgpt_running(self):
        proc_normal = MagicMock()
        proc_normal.info = {'name': 'ChatGPT.exe', 'exe': r'C:\Program Files\WindowsApps\OpenAI.Codex\ChatGPT.exe'}
        proc_anim = MagicMock()
        proc_anim.info = {'name': 'Codex.exe', 'exe': r'D:\ChatGPT\codex-startup-animation\dist\Codex.exe'}
        proc_other = MagicMock()
        proc_other.info = {'name': 'notepad.exe', 'exe': r'C:\Windows\notepad.exe'}

        with patch('psutil.process_iter', return_value=[proc_other, proc_anim]):
            self.assertFalse(sal.is_codex_or_chatgpt_running())

        with patch('psutil.process_iter', return_value=[proc_other, proc_normal]):
            self.assertTrue(sal.is_codex_or_chatgpt_running())

    def test_activate_running_codex_existing_window(self):
        with patch.object(sal, 'get_running_codex_pids', return_value={1234}):
            with patch.object(sal, 'find_codex_window', return_value=9999):
                with patch.object(sal, 'bring_window_to_front', return_value=True) as mock_bring:
                    res = sal.activate_running_codex()
                    self.assertTrue(res)
                    mock_bring.assert_called_once_with(9999)

    def test_activate_running_codex_background_tray(self):
        with patch.object(sal, 'get_running_codex_pids', return_value={1234}):
            with patch.object(sal, 'find_codex_window', side_effect=[None, 8888]):
                with patch.object(sal, 'bring_window_to_front', return_value=True):
                    with patch('os.startfile') as mock_startfile:
                        res = sal.activate_running_codex()
                        self.assertTrue(res)
                        self.assertTrue(mock_startfile.called)

if __name__ == '__main__':
    unittest.main()

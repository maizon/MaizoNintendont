#!/usr/bin/env python3
"""No hardware assertions: only safe file transformation and valid INI binding."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('enable_select_return.py')
spec = importlib.util.spec_from_file_location('enable_select_return', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

BASE = '[Twin USB Wireless]\nVID=0810\nPID=0001\nPower=6,10\nA=5,20\nMultiIn=4\nMultiInValue=02\n'

class SelectPowerTests(unittest.TestCase):
    def test_replaces_only_power_and_retains_multiin(self):
        patched = module.bind_power(BASE, 7, 0x40)
        self.assertEqual(patched.count('Power='), 1)
        self.assertIn('Power=07,40\n', patched)
        self.assertIn('MultiIn=4\nMultiInValue=02\n', patched)
        self.assertIn('A=5,20', patched)
        self.assertNotIn('Power=6,10', patched)

    def test_appends_if_no_power(self):
        patched = module.bind_power('VID=0079\nPID=0006', 1, 0x01)
        self.assertTrue(patched.endswith('Power=01,01\n'))

    def test_preserves_crlf(self):
        patched = module.bind_power(BASE.replace('\n', '\r\n'), 6, 8)
        self.assertIn('Power=06,08\r\n', patched)
        self.assertNotIn('\r\r\n', patched)

    def test_rejects_unknown_bit_and_offset(self):
        for offset, mask in [(64,1), (-1,1), (0,0), (0,3), (0,256), (0,-1)]:
            with self.subTest(offset=offset, mask=mask):
                with self.assertRaises(ValueError):
                    module.bind_power(BASE, offset, mask)

    def test_rejects_unsafe_configs(self):
        invalid = [BASE + 'Power=0,80\n', BASE.replace('VID=0810', 'VID=garbage'),
                   BASE.replace('PID=0001', ''), BASE + 'PID=0002\n',
                   BASE + '\0', BASE + '#' * 0x900]
        for sample in invalid:
            with self.subTest(sample=sample[:30]):
                with self.assertRaises(ValueError):
                    module.bind_power(sample, 7, 0x40)

    def test_cli_refuses_to_overwrite_any_file(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = Path(td)/'original.ini', Path(td)/'updated.ini'
            a.write_text(BASE)
            b.write_text('never overwrite me')
            cmd = [sys.executable, str(SCRIPT), str(a), str(b), '--offset', '6', '--mask', '0x10']
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(b.read_text(), 'never overwrite me')
            self.assertEqual(a.read_text(), BASE)
            b.unlink()
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertIn('Power=06,10', b.read_text())
            self.assertEqual(a.read_text(), BASE)

if __name__ == '__main__':
    unittest.main()

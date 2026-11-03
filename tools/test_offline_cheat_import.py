#!/usr/bin/env python3
"""Offline Gecko archive import tests without any network access."""
from pathlib import Path
import importlib.util
import io
import tempfile
import unittest
import zipfile

modpath=Path(__file__).with_name("import_offline_gamecube_cheats.py")
spec=importlib.util.spec_from_file_location("gecko_offline",modpath)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class GeckoArchiveTest(unittest.TestCase):
    def archive(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("GeckoArchive-main/codes/GALE01.txt",
                       "GALE01\nMelee\n\nInfinite lives\n041C3374 38030000\n")
            z.writestr("GeckoArchive-main/codes/GMSE01.txt",
                       "GMSE01\nMario\n\nMoonjump\n01234567 89ABCDEF\n")
            z.writestr("GeckoArchive-main/codes/GBAD00.txt",
                       "GBAD00\nBad\n\nNo codes\n")
            z.writestr("GeckoArchive-main/codes/GALE01.txt/../../bad.txt","hacked")
            z.writestr("GeckoArchive-main/codes/ZAAA01.txt",
                       "ZAAA01\nbad\n\nX\n01234567 89ABCDEF\n")
        return buf.getvalue()

    def test_valid_and_invalid(self):
        self.assertTrue(mod.valid_txt(b"GALE01\nMelee\n\nCheat\n041C3374 38030000\n","GALE01"))
        self.assertFalse(mod.valid_txt(b"<html>no cheats found</html>","GALE01"))
        self.assertFalse(mod.valid_txt(b"GALE01\nMelee\nno cheats\n","GALE01"))
        self.assertFalse(mod.valid_txt(b"GMSE01\nMario\nC\n041C3374 38030000\n","GALE01"))

    def test_skip_existing_and_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            count,skipped=mod.unpack_archive(self.archive(),root)
            self.assertEqual(count,2)
            self.assertGreaterEqual(skipped,1)
            folder=Path(root)/"txtcodes"
            self.assertTrue((folder/"GALE01.txt").exists())
            self.assertFalse((Path(root)/"bad.txt").exists())
            (folder/"GMSE01.txt").write_text("USER CUSTOM")
            count,_=mod.unpack_archive(self.archive(),root)
            self.assertEqual(count,0)
            self.assertEqual((folder/"GMSE01.txt").read_text(),"USER CUSTOM")
            count,_=mod.unpack_archive(self.archive(),root,overwrite=True)
            self.assertEqual(count,2)
            self.assertIn("Moonjump",(folder/"GMSE01.txt").read_text())

if __name__=="__main__":
    unittest.main()

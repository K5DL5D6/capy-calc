import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from desktop_integration import APP_ID, ICON_DIR, install_desktop, titlebar_layout


class IconTests(unittest.TestCase):
    def test_vector_sources(self):
        for path in (ICON_DIR / f"hicolor/scalable/apps/{APP_ID}.svg",
                     ICON_DIR / "capy-calc-about.svg"):
            with self.subTest(path=path):
                root = ET.parse(path).getroot()
                self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
                self.assertEqual(root.attrib["viewBox"], "0 0 128 128")

    def test_consistent_icon(self):
        main_icon = ICON_DIR / f"hicolor/scalable/apps/{APP_ID}.svg"
        self.assertEqual(main_icon.read_bytes(), (ICON_DIR / "capy-calc-about.svg").read_bytes())

    def test_png_sizes(self):
        images = [(ICON_DIR / f"hicolor/{n}x{n}/apps/{APP_ID}.png", n)
                  for n in (32, 64, 128, 256)]
        images.append((ICON_DIR / "capy-calc-about.png", 144))
        for path, size in images:
            with self.subTest(path=path):
                data = path.read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(struct.unpack(">II", data[16:24]), (size, size))
                self.assertEqual(data[25], 6)  # RGBA

    def test_titlebar_layout(self):
        for original, expected in (
            ("icon:minimize,maximize,close", ":minimize,maximize,close"),
            ("close,icon,minimize:maximize", "close,minimize:maximize"),
            ("menu:icon,close", "menu:close"),
            (":minimize,close", ":minimize,close"),
            ("icon:icon", ":"),
            (None, ":minimize,maximize,close"),
        ):
            with self.subTest(layout=original):
                self.assertEqual(titlebar_layout(original), expected)

    def test_desktop_registration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            desktop = install_desktop(root)
            self.assertEqual(desktop.name, f"{APP_ID}.desktop")
            content = desktop.read_text(encoding="utf-8")
            self.assertIn(f"Icon={APP_ID}\n", content)
            self.assertIn("main.py", content)
            for source in (ICON_DIR / "hicolor").glob("*/apps/*"):
                self.assertEqual(source.read_bytes(), (root / "icons" / source.relative_to(ICON_DIR)).read_bytes())
            self.assertEqual(desktop, install_desktop(root))


if __name__ == "__main__":
    unittest.main()

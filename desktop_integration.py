"""Registro local de Capy Calc en el escritorio Linux."""

import os
import shutil
import sys
from pathlib import Path

APP_ID = "app.capycalc.desktop"
PROJECT_DIR = Path(__file__).resolve().parent
ICON_DIR = PROJECT_DIR / "assets" / "icons"


def titlebar_layout(layout):
    """Conserva los controles del escritorio sin duplicar el ícono."""
    if layout is None:
        layout = ":minimize,maximize,close"
    return ":".join(
        ",".join(token for token in side.split(",") if token.strip() and token.strip() != "icon")
        for side in layout.split(":")
    )


def _exec_arg(value):
    value = str(value).replace("%", "%%")
    for char in ('\\', '"', '`', '$'):
        value = value.replace(char, '\\' + char)
    return '"' + value + '"'


def _desktop_value(value):
    return value.replace('\\', '\\\\').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')


def install_desktop(data_home=None):
    if data_home is None:
        configured = Path(os.environ.get("XDG_DATA_HOME", ""))
        data_home = configured if configured.is_absolute() else Path.home() / ".local/share"
    data_home = Path(data_home)

    for source in (ICON_DIR / "hicolor").glob("*/apps/*"):
        target = data_home / "icons" / source.relative_to(ICON_DIR)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    desktop_file = data_home / "applications" / f"{APP_ID}.desktop"
    desktop_file.parent.mkdir(parents=True, exist_ok=True)
    command = _desktop_value(f"{_exec_arg(sys.executable)} {_exec_arg(PROJECT_DIR / 'main.py')}")
    desktop_file.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Capy Calc\n"
        "Comment=Calculadora estándar y científica\n"
        f"Exec={command}\n"
        f"Icon={APP_ID}\n"
        "Terminal=false\n"
        "Categories=Utility;Calculator;\n"
        "StartupNotify=true\n",
        encoding="utf-8",
    )
    return desktop_file


if __name__ == "__main__":
    print(f"Acceso de escritorio registrado: {install_desktop()}")

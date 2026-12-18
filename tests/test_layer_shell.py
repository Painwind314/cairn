"""Tests du support Wayland wlr-layer-shell (couche overlay)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from src.cairn.config import Config
from src.cairn.ui.layer_shell import is_layer_shell_available, wants_layer_shell


def test_wants_layer_shell_auto_on_niri_hyprland_sway():
    for desktop in ("niri", "Hyprland", "sway", "river", ""):
        env = {"WAYLAND_DISPLAY": "wayland-1", "XDG_CURRENT_DESKTOP": desktop}
        assert wants_layer_shell(None, env, platform_name="wayland", available=True) is True


def test_wants_layer_shell_auto_off_on_kde_and_gnome():
    for desktop in ("KDE", "ubuntu:GNOME", "GNOME"):
        env = {"WAYLAND_DISPLAY": "wayland-1", "XDG_CURRENT_DESKTOP": desktop}
        assert wants_layer_shell(None, env, platform_name="wayland", available=True) is False


def test_wants_layer_shell_never_off_wayland_or_without_plugin():
    env = {"WAYLAND_DISPLAY": "wayland-1", "XDG_CURRENT_DESKTOP": "niri"}
    assert wants_layer_shell(True, env, platform_name="xcb", available=True) is False
    assert wants_layer_shell(True, env, platform_name="offscreen", available=True) is False
    assert wants_layer_shell(True, env, platform_name="wayland", available=False) is False


def test_wants_layer_shell_explicit_override():
    env_niri = {"WAYLAND_DISPLAY": "wayland-1", "XDG_CURRENT_DESKTOP": "niri"}
    env_kde = {"WAYLAND_DISPLAY": "wayland-1", "XDG_CURRENT_DESKTOP": "KDE"}
    assert wants_layer_shell(False, env_niri, platform_name="wayland", available=True) is False
    assert wants_layer_shell(True, env_kde, platform_name="wayland", available=True) is True


def test_is_layer_shell_available_checks_qml_import_paths(tmp_path: Path):
    assert is_layer_shell_available(env={}, qml_import_paths=[str(tmp_path)]) is False
    qmldir = tmp_path / "org" / "kde" / "layershell" / "qmldir"
    qmldir.parent.mkdir(parents=True)
    qmldir.write_text("module org.kde.layershell\n", encoding="utf-8")
    assert is_layer_shell_available(env={}, qml_import_paths=[str(tmp_path)]) is True


def test_config_roundtrip_layer_shell(tmp_path: Path):
    path = tmp_path / "config.json"
    cfg = Config()
    assert cfg.layer_shell is None
    cfg.layer_shell = True
    cfg.save(path)
    assert Config.load(path).layer_shell is True
    cfg.layer_shell = False
    cfg.save(path)
    assert Config.load(path).layer_shell is False


def test_all_windows_load_plain_and_layer_modes():
    """Toutes les fenêtres QML doivent se charger sans erreur dans les deux modes."""
    import subprocess

    script = """
import os, sys, tempfile
from pathlib import Path
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from src.cairn import cards_db
from src.cairn.app import QML_DIR, WINDOWS
from src.cairn.ui.bridge import TrackerBridge
from src.cairn.ui.layer_shell import is_layer_shell_available, register_overlay_window

cards_db.CardsDb.load = classmethod(lambda cls, path=None: cls([]))

mode = sys.argv[1]
force = mode == "layer"
app = QGuiApplication([sys.argv[0]])
with tempfile.TemporaryDirectory() as tmp:
    bridge = TrackerBridge(
        logs_root=Path(tmp),
        history_path=Path(tmp) / "history.sqlite",
        poll_ms=100_000,
        assume_running=True,
    )
    active = register_overlay_window(force=force)
    if force and not is_layer_shell_available():
        bridge.shutdown()
        sys.exit(0)
    assert active is force, (active, force)

    engine = QQmlApplicationEngine()
    errors = []
    engine.warnings.connect(lambda ws: errors.extend(w.toString() for w in ws))
    engine.rootContext().setContextProperty("tracker", bridge)
    for name in WINDOWS:
        engine.load(QUrl.fromLocalFile(str(QML_DIR / name)))

    assert len(engine.rootObjects()) == len(WINDOWS), (len(engine.rootObjects()), errors)
    assert not errors, errors

    for obj in engine.rootObjects():
        title = obj.property("title") or ""
        if title.startswith("Cairn ·"):
            assert bool(obj.property("layerShellActive")) is force, (title, obj.property("layerShellActive"))
            obj.moveOverlay(120, 140)
            assert obj.property("overlayX") == 120
            assert obj.property("overlayY") == 140
        else:
            assert obj.property("layerShellActive") is None, title

    del engine
    bridge.shutdown()
"""
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    for mode in ("plain", "layer"):
        proc = subprocess.run(
            [sys.executable, "-c", script, mode],
            capture_output=True,
            text=True,
            env=env,
            timeout=30,
        )
        assert proc.returncode == 0, f"mode={mode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"


def test_layer_drag_1_to_1_under_scale():
    """Le glisser en mode layer-shell doit rester 1:1 même sous scale != 1."""
    import subprocess

    script = """
import sys
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest

from src.cairn.ui.layer_shell import QML_DIR, is_layer_shell_available, register_overlay_window

if not is_layer_shell_available():
    sys.exit(0)

app = QGuiApplication([sys.argv[0]])
assert register_overlay_window(force=True) is True
engine = QQmlApplicationEngine()
warnings = []
engine.warnings.connect(lambda ws: warnings.extend(w.toString() for w in ws))
engine.loadData(f'''
import QtQuick
import Cairn.Shell 1.0
import "{QML_DIR.as_uri()}"

OverlayWindow {{
    id: win
    width: 300
    height: 300
    defaultX: 100
    defaultY: 120
    visible: true
    Rectangle {{
        width: 200
        height: 200
        scale: 1.5
        transformOrigin: Item.TopLeft
        OverlayDragHandler {{ id: dh; window: win }}
    }}
}}
'''.encode())
assert not warnings, warnings
w = engine.rootObjects()[0]
app.processEvents()

# Départ (100, 120), glisser de (+300, +200) au-delà du bord de fenêtre
QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, QPointF(60, 60).toPoint())
QTest.mouseMove(w, QPointF(110, 100).toPoint())
app.processEvents()
# La fenêtre ne bouge pas en cours de glisser (évite le double comptage Wayland)
assert (w.property("overlayX"), w.property("overlayY")) == (100, 120)

QTest.mouseMove(w, QPointF(360, 260).toPoint())
app.processEvents()
assert (w.property("overlayX"), w.property("overlayY")) == (100, 120)

QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, QPointF(360, 260).toPoint())
app.processEvents()
# Au relâché : déplacement exact 1:1 (+300, +200) sans dérive liée à scale=1.5
assert (w.property("overlayX"), w.property("overlayY")) == (400, 320), (
    w.property("overlayX"), w.property("overlayY")
)
assert not warnings, warnings
"""
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    proc = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"

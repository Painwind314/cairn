"""Support Wayland ``wlr-layer-shell`` (couche ``overlay``) pour les panneaux.

Sous Niri (et autres compositeurs Wayland sans règle de promotion en couche
overlay), une fenêtre plein écran recouvre toutes les fenêtres ``xdg_toplevel``
— même flottantes. La seule surface affichée au-dessus d'un jeu en vrai plein
écran est une surface ``zwlr_layer_surface_v1`` placée sur la couche
``LayerOverlay``.

Ce module détecte si ``org.kde.layershell`` (paquet ``layer-shell-qt``) est
disponible pour Qt6, décide s'il faut l'activer, et enregistre le type QML
``Cairn.Shell 1.0 / OverlayWindow`` pointant soit vers
``OverlayWindowLayer.qml`` (layer-shell actif), soit vers
``OverlayWindowPlain.qml`` (fenêtre Qt classique, repli transparent si
``layer-shell-qt`` n'est pas installé).
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

QML_DIR = Path(__file__).resolve().parent / "qml"
_PLAIN_QML = QML_DIR / "OverlayWindowPlain.qml"
_LAYER_QML = QML_DIR / "OverlayWindowLayer.qml"


def is_layer_shell_available(
    env: Mapping[str, str] | None = None,
    qml_import_paths: list[str] | None = None,
) -> bool:
    """Vrai si le module QML ``org.kde.layershell`` est présent pour ce Qt."""
    paths: list[Path] = []
    if qml_import_paths is not None:
        paths.extend(Path(p) for p in qml_import_paths if p)
    else:
        try:
            from PySide6.QtCore import QLibraryInfo

            qt_qml = QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath)
            if qt_qml:
                paths.append(Path(qt_qml))
        except Exception:
            pass
    env_map = os.environ if env is None else env
    for var in ("QML_IMPORT_PATH", "QML2_IMPORT_PATH"):
        raw = env_map.get(var, "")
        for part in raw.split(os.pathsep):
            if part:
                paths.append(Path(part))
    return any((p / "org" / "kde" / "layershell" / "qmldir").is_file() for p in paths)


def _current_platform_name(env: Mapping[str, str]) -> str:
    """Nom du backend Qt actif (``wayland``, ``xcb``, ``offscreen``…)."""
    try:
        from PySide6.QtGui import QGuiApplication

        if QGuiApplication.instance() is not None:
            return QGuiApplication.platformName()
    except Exception:
        pass
    qpa = env.get("QT_QPA_PLATFORM", "")
    if qpa:
        return qpa.split(";")[0].strip()
    return "wayland" if env.get("WAYLAND_DISPLAY") else ""


def wants_layer_shell(
    choice: bool | None,
    env: Mapping[str, str] | None = None,
    platform_name: str | None = None,
    available: bool | None = None,
) -> bool:
    """Faut-il placer les overlays Cairn sur la couche Wayland ``overlay`` ?

    Jamais hors Wayland (X11/XWayland/offscreen), ni si ``layer-shell-qt`` est
    absent. En mode automatique (``choice is None``) : actif sous Wayland hors
    KDE (KWin a ses règles ``cairn-*``) et hors GNOME (Mutter n'implémente pas
    ``wlr-layer-shell``) — donc Niri, Hyprland, Sway, River, etc.
    """
    env_map = os.environ if env is None else env
    plat = _current_platform_name(env_map) if platform_name is None else platform_name
    if not plat.startswith("wayland"):
        return False
    avail = is_layer_shell_available(env_map) if available is None else available
    if not avail:
        return False
    if choice is not None:
        return bool(choice)
    desktop = env_map.get("XDG_CURRENT_DESKTOP", "").upper()
    if "KDE" in desktop or "GNOME" in desktop:
        return False
    return True


def register_overlay_window(
    choice: bool | None = None,
    *,
    force: bool | None = None,
) -> bool:
    """Enregistre ``Cairn.Shell 1.0 / OverlayWindow`` avant le chargement QML.

    Retourne Vrai si les overlays utilisent ``wlr-layer-shell``.
    """
    from PySide6.QtCore import QUrl
    from PySide6.QtQml import qmlRegisterType

    active = wants_layer_shell(choice) if force is None else (
        bool(force) and is_layer_shell_available()
    )
    target = _LAYER_QML if active else _PLAIN_QML
    qmlRegisterType(QUrl.fromLocalFile(str(target)), "Cairn.Shell", 1, 0, "OverlayWindow")
    return active

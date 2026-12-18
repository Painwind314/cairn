import QtQuick
import Cairn.Shell 1.0

// Base de tous les widgets flottants : sans bordure, au-dessus du jeu,
// déplaçable, et qui retient où on l'a posé.
//
// Persistance : sous Wayland xdg-shell (KWin), c'est la règle « cairn-pos-* »
// en mode Remember (4) qui fait le travail (cf. tools/install_kwin_rule.sh).
// Sous X11, XWayland et Wayland layer-shell (Niri, Hyprland, Sway),
// PositionMemory place et mémorise la fenêtre directement.
OverlayWindow {
    id: win

    // clé de persistance ET suffixe de la règle KWin ; doit rester stable
    required property string widgetName
    layerScope: "cairn-" + widgetName
    readonly property real u: tracker.barScale

    color: "transparent"
    // Qt.Tool a été essayé ici pour sortir les overlays de l'Alt+Tab, puis
    // RETIRÉ : sous Wayland il n'a aucun effet sur le compositeur (KWin
    // continue de voir « type=0, utility=false », vérifié par script), mais il
    // change côté Qt la gestion du focus et des événements de survol — les
    // widgets devenaient difficiles à viser à la souris.
    // C'est la règle KWin « cairn-overlay » (skipswitcher/skiptaskbar/skippager)
    // qui fait tout le travail, et elle le fait bien. Ne pas le remettre.
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint

    // palette commune (braise sur ardoise, cf. cahier des charges)
    // palette : voir Theme.qml (source unique du design system)
    readonly property Theme thm: Theme {}
    readonly property color bg: thm.bg
    readonly property color line: thm.lineSolid
    readonly property color text: thm.text
    readonly property color muted: thm.textDim
    readonly property color accent: thm.gold
    readonly property color good: thm.good
    readonly property color bad: thm.bad

    x: defaultX
    y: defaultY
    // position retenue : la remet au lancement, la note quand elle change
    PositionMemory { window: win; name: win.widgetName }

    // Gardé pour compatibilité : les widgets utilisent OverlayDragHandler.
    function grabbed(active) {
        if (active && !win.layerShellActive)
            win.startSystemMove()
    }
}

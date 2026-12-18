import QtQuick

// Fenêtre d'overlay classique (X11, XWayland, KWin ou repli sans layer-shell-qt).
// Expose exactement la même interface que OverlayWindowLayer.qml.
Window {
    id: win

    readonly property bool layerShellActive: false
    property string layerScope: "cairn"
    property int defaultX: 0
    property int defaultY: 0
    property int overlayX: defaultX
    property int overlayY: defaultY
    readonly property int posX: win.x
    readonly property int posY: win.y

    function moveOverlay(nx, ny) {
        var maxX = Screen.width > 0 ? Math.max(0, Math.round(Screen.width - width)) : Math.max(0, Math.round(nx))
        var maxY = Screen.height > 0 ? Math.max(0, Math.round(Screen.height - height)) : Math.max(0, Math.round(ny))
        var cx = Math.max(0, Math.min(maxX, Math.round(nx)))
        var cy = Math.max(0, Math.min(maxY, Math.round(ny)))
        overlayX = cx
        overlayY = cy
        x = cx
        y = cy
    }
}

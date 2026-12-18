import QtQuick

// Déplacement d'une fenêtre d'overlay :
// — Mode fenêtre normale (X11 / XWayland / KWin) : confie au compositeur via
//   startSystemMove().
// — Mode Wayland layer-shell : zwlr_layer_surface_v1 n'a pas de déplacement
//   système, donc on met à jour overlayX / overlayY (= marges left / top),
//   cadencé sur frameSwapped (avec filet de sécurité) pour éviter le double
//   comptage des coordonnées locales avant que le compositeur déplace la surface.
DragHandler {
    id: drag

    required property Window window
    target: null

    property real _grabWinX: 0
    property real _grabWinY: 0
    property bool _waitFrame: false

    function _winPos(pt) {
        if (!drag.parent || !window || !window.contentItem)
            return pt
        return drag.parent.mapToItem(window.contentItem, pt.x, pt.y)
    }

    onActiveChanged: {
        if (!active) {
            _waitFrame = false
            unlockFallback.stop()
            return
        }
        if (!window.layerShellActive) {
            window.startSystemMove()
            return
        }
        var p = _winPos(centroid.pressPosition)
        _grabWinX = p.x
        _grabWinY = p.y
        _waitFrame = false
    }

    onCentroidChanged: {
        if (!active || !window.layerShellActive || _waitFrame)
            return
        var p = _winPos(centroid.position)
        var dx = Math.round(p.x - _grabWinX)
        var dy = Math.round(p.y - _grabWinY)
        if (dx === 0 && dy === 0)
            return
        var oldX = window.overlayX
        var oldY = window.overlayY
        window.moveOverlay(oldX + dx, oldY + dy)
        if (window.overlayX !== oldX || window.overlayY !== oldY) {
            _waitFrame = true
            unlockFallback.restart()
        }
    }

    readonly property Timer unlockFallback: Timer {
        interval: 32
        onTriggered: drag._waitFrame = false
    }

    readonly property Connections frameWatch: Connections {
        target: drag.window
        enabled: Boolean(drag.window && drag.window.layerShellActive)
        function onFrameSwapped() {
            drag._waitFrame = false
            unlockFallback.stop()
        }
    }
}

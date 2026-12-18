import QtQuick

// Déplacement d'une fenêtre d'overlay :
// — Mode fenêtre normale (X11 / XWayland / KWin) : confie au compositeur via
//   startSystemMove().
// — Mode Wayland layer-shell : garde la fenêtre immobile pendant le glisser et
//   change le curseur en croix de déplacement (SizeAllCursor), puis déplace la
//   fenêtre d'un coup au relâché selon le delta exact (scenePosition -
//   scenePressPosition). Sans bouger la surface pendant la capture souris,
//   Wayland ne décale jamais l'origine des coordonnées : aucun double comptage
//   ni effet d'échelle parasite.
DragHandler {
    id: drag

    required property Window window
    target: null
    cursorShape: active ? Qt.SizeAllCursor : undefined

    property int _startX: 0
    property int _startY: 0
    property int _lastDx: 0
    property int _lastDy: 0
    property bool _draggingLayer: false

    function _syncDelta() {
        _lastDx = Math.round(centroid.scenePosition.x - centroid.scenePressPosition.x)
        _lastDy = Math.round(centroid.scenePosition.y - centroid.scenePressPosition.y)
    }

    onActiveChanged: {
        if (!window)
            return
        if (active) {
            if (!window.layerShellActive) {
                window.startSystemMove()
                return
            }
            _startX = window.overlayX
            _startY = window.overlayY
            _draggingLayer = true
            _syncDelta()
        } else if (_draggingLayer) {
            _draggingLayer = false
            _syncDelta()
            if (window.visible)
                window.moveOverlay(_startX + _lastDx, _startY + _lastDy)
        }
    }

    onCentroidChanged: {
        if (active && _draggingLayer)
            _syncDelta()
    }
}

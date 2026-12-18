import QtQuick
import org.kde.layershell 1.0 as LayerShell

// Fenêtre d'overlay Wayland via wlr-layer-shell (couche Overlay).
//
// Sous Niri (et autres compositeurs wlroots/Smithay), un jeu en vrai plein
// écran recouvre toute fenêtre xdg_toplevel, même flottante. Placer l'overlay
// sur LayerOverlay le garde visible au-dessus du jeu, sans voler le focus
// clavier, et sans décaler les fenêtres pavées (exclusionZone: -1).
Window {
    id: win

    readonly property bool layerShellActive: true
    property string layerScope: "cairn"
    property int defaultX: 0
    property int defaultY: 0
    property int overlayX: defaultX
    property int overlayY: defaultY
    readonly property int posX: overlayX
    readonly property int posY: overlayY

    // En wlr-layer-shell avec ancrage Top|Left uniquement, une taille 0×0 est
    // une erreur de protocole (invalid_size) qui déconnecte le client.
    width: 1
    height: 1
    minimumWidth: 1
    minimumHeight: 1

    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.scope: win.layerScope
    LayerShell.Window.margins.left: Math.max(0, win.overlayX)
    LayerShell.Window.margins.top: Math.max(0, win.overlayY)

    function moveOverlay(nx, ny) {
        var maxX = Screen.width > 0 ? Math.max(0, Math.round(Screen.width - width)) : Math.max(0, Math.round(nx))
        var maxY = Screen.height > 0 ? Math.max(0, Math.round(Screen.height - height)) : Math.max(0, Math.round(ny))
        var cx = Math.max(0, Math.min(maxX, Math.round(nx)))
        var cy = Math.max(0, Math.min(maxY, Math.round(ny)))
        if (cx === overlayX && cy === overlayY)
            return
        overlayX = cx
        overlayY = cy
        // QWaylandLayerSurface::setMargins() envoie zwlr_layer_surface_v1.set_margin
        // sans commit immédiat : update() force le wl_surface.commit au frame suivant.
        win.update()
    }
}

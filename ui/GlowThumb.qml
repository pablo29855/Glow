import QtQuick

// A 16:9 picture of a look. Only a live one animates; the rest show one still moment,
// drawn once into a texture.
Rectangle {
    id: thumb
    property var look: glowState
    property var modes: glowState.modes
    property bool live: false
    color: Theme.thumb
    radius: 5
    layer.enabled: !live

    Repeater {
        model: thumb.modes
        GlowLayer {
            required property var modelData
            anchors.fill: parent
            mode: modelData
            look: thumb.look
            clock: thumb.live ? previewClock : stillClock
            bars: 14
            depthScale: 2.6
        }
    }
}

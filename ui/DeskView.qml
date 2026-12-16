import QtQuick

// Your monitors as they are arranged, each with the glow drawn by the real shader.
// The glow is drawn 1.7 times deeper so it reads at this size; geometry stays in
// real pixels of each monitor.
Item {
    id: deskView
    readonly property var screens: backend.screens
    readonly property int count: screens.length
    readonly property real deskX: Math.min(...screens.map(s => s.x))
    readonly property real deskY: Math.min(...screens.map(s => s.y))
    readonly property real wide: Math.max(...screens.map(s => s.x + s.w)) - deskX
    readonly property real tall: Math.max(...screens.map(s => s.y + s.h)) - deskY
    readonly property real gap: 10
    readonly property real k: count ? Math.min((width - gap * (count - 1)) / wide, (height - 46) / tall, 0.42) : 0
    readonly property real x0: (width - wide * k - gap * (count - 1)) / 2
    readonly property real y0: (height - tall * k) / 2 + 4
    readonly property var centres: screens.map(s => s.x + s.w / 2)
    readonly property real span: count ? Math.max(...centres) - Math.min(...centres) : 0

    Repeater {
        model: deskView.screens
        Item {
            id: box
            required property var modelData
            required property int index
            x: deskView.x0 + (modelData.x - deskView.deskX) * deskView.k + deskView.gap * index
            y: deskView.y0 + (modelData.y - deskView.deskY) * deskView.k
            width: modelData.w * deskView.k
            height: modelData.h * deskView.k

            Rectangle {
                anchors.fill: parent
                anchors.margins: -2
                color: "#2A2E3D"
            }
            Rectangle {
                anchors.fill: parent
                color: "#141722"
                Text {
                    anchors.centerIn: parent
                    visible: deskView.count > 1
                    text: "Pantalla " + (box.index + 1)
                    color: "#6F768C"
                    font.pixelSize: 13
                    font.family: Theme.text
                }
            }
            Repeater {
                model: backend.values.ENABLED ? glowState.modes : []
                GlowLayer {
                    required property var modelData
                    anchors.fill: parent
                    mode: modelData
                    view: Qt.vector4d(0, 0, box.modelData.w, box.modelData.h)
                    monitor: Qt.vector4d(box.modelData.x, box.modelData.y, box.modelData.w, box.modelData.h)
                    desk: Qt.vector4d(deskView.deskX, deskView.deskY, deskView.wide, deskView.tall)
                    monitorIndex: box.index
                    monitorCount: deskView.count
                    monitorPan: deskView.span ? (deskView.centres[box.index] - Math.min(...deskView.centres)) / deskView.span : 0.5
                    bars: 12 * deskView.count
                    clock: previewClock
                    depthScale: 1.7
                }
            }
        }
    }

    Rectangle {   // the effect is off: say so over the monitors
        anchors.fill: parent
        visible: !backend.values.ENABLED
        color: "#B80B0D14"
        Text {
            anchors.centerIn: parent
            text: "Efecto apagado"
            color: Theme.onstage
            font.pixelSize: 17
            font.family: Theme.text
        }
    }
}

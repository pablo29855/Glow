import QtQuick

// Frames the screen or window GLOW takes its colours from, for a moment.
Item {
    id: frame
    property string label

    Rectangle {
        anchors.fill: parent
        color: "transparent"
        border.width: 8
        border.color: "#00E5FF"
    }
    Rectangle {
        anchors.centerIn: parent
        width: Math.min(560, parent.width - 24)
        height: 72
        radius: 10
        color: "#0E1218"
        Text {
            anchors.fill: parent
            anchors.margins: 12
            text: "GLOW toma los colores de aquí · " + frame.label
            color: "#FFFFFF"
            font.pixelSize: 22
            font.weight: Font.DemiBold
            font.family: "Segoe UI"
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: Text.AlignHCenter
        }
    }
    SequentialAnimation on opacity {
        running: true
        PauseAnimation { duration: 1400 }
        NumberAnimation { to: 0; duration: 400 }
    }
}

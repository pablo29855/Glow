import QtQuick

// Where the bass, mids and treble sound, left to right, and how loud.
Column {
    id: field
    spacing: 2
    readonly property var dots: ["#FF6B57", "#FFD166", "#59D8FF"]
    readonly property var lefts: [previewClock.bandsL.x, previewClock.bandsL.y, previewClock.bandsL.z]
    readonly property var rights: [previewClock.bandsR.x, previewClock.bandsR.y, previewClock.bandsR.z]
    readonly property bool hearing: previewClock.music > 0.01

    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 16
        Text { text: "Izquierda"; color: Theme.dimstage; font.pixelSize: 13; font.family: Theme.text; y: 6 }
        Item {
            id: axis
            width: Math.max(140, field.width - 2 * 16 - 150)
            height: 38
            Rectangle { x: 0; y: 15; width: parent.width; height: 2; radius: 1; color: "#343949" }
            Rectangle { x: parent.width / 2 - 1; y: 10; width: 2; height: 12; color: "#343949" }
            Repeater {
                model: 3
                Rectangle {
                    required property int index
                    readonly property real l: field.lefts[index]
                    readonly property real r: field.rights[index]
                    readonly property real level: Math.max(l, r)
                    readonly property real pan: l + r > 1e-4 ? r / (l + r) : 0.5
                    width: 22
                    height: 22
                    radius: 11
                    x: pan * axis.width - 11
                    y: 16 - 11
                    z: 1
                    color: field.dots[index]
                    scale: 0.35 + 0.75 * level
                    opacity: field.hearing ? 0.35 + 0.65 * level : 0
                }
            }
        }
        Text { text: "Derecha"; color: Theme.dimstage; font.pixelSize: 13; font.family: Theme.text; y: 6 }
    }
    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 20
        Repeater {
            model: ["Graves", "Medios", "Agudos"]
            Row {
                required property string modelData
                required property int index
                spacing: 7
                Rectangle { width: 9; height: 9; radius: 5; color: field.dots[index]; anchors.verticalCenter: parent.verticalCenter }
                Text { text: modelData; color: Theme.dimstage; font.pixelSize: 13; font.family: Theme.text }
            }
        }
    }
}

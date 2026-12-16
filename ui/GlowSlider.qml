import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// A setting with its name, value, track and hint. Texts and range: backend.fields[key].
Item {
    id: row
    required property string key
    readonly property var field: backend.fields[key]
    readonly property real value: backend.values[key]
    Layout.fillWidth: true
    Layout.preferredWidth: 1
    implicitHeight: column.implicitHeight + 20

    function shown(v) {
        switch (field.fmt) {
        case "%": return Math.round(v * 100) + " %"
        case "px": return Math.round(v) + " px"
        case "x2": return "×" + v.toFixed(2)
        case "x1": return "×" + v.toFixed(1)
        case "f1": return v.toFixed(1)
        case "f3": return v.toFixed(3)
        case "s1": return v.toFixed(1) + " s"
        case "s2": return v.toFixed(2) + " s"
        case "pct1": return (v * 100).toFixed(1) + " %"
        case "per_s": return v.toFixed(1) + " /s"
        case "ms": return Math.round(v * 1000) + " ms"
        }
        return String(v)
    }

    Column {
        id: column
        y: 10
        width: parent.width

        Item {
            width: parent.width
            height: name.implicitHeight
            Text {
                id: name
                text: row.field.label
                color: Theme.ink
                font.weight: Font.DemiBold
                font.pixelSize: 15
                font.family: Theme.text
            }
            Text {
                anchors.right: parent.right
                text: row.shown(row.value)
                color: Theme.ink
                font.pixelSize: 15
                font.family: Theme.text
                font.features: { "tnum": 1 }
            }
        }

        Slider {
            id: slider
            width: parent.width
            height: 30
            padding: 0
            from: row.field.lo
            to: row.field.hi
            stepSize: row.field.step
            snapMode: Slider.SnapAlways
            value: row.value
            focusPolicy: Qt.StrongFocus
            Accessible.name: row.field.label
            onMoved: backend.change(row.key, value)

            background: Item {
                y: (slider.height - 6) / 2
                width: slider.width
                height: 6
                AccentBar { anchors.fill: parent; radius: 3 }
                Rectangle {   // the part not reached yet
                    anchors.right: parent.right
                    width: parent.width * (1 - slider.visualPosition)
                    height: 6
                    radius: 3
                    color: Theme.line
                }
            }
            handle: Rectangle {
                x: slider.visualPosition * (slider.width - width)
                y: (slider.height - height) / 2
                width: 20
                height: 20
                radius: 10
                color: Theme.surface
                border.width: 2
                border.color: Theme.ink
                FocusRing { shown: slider.visualFocus; cornerRadius: 10 }
            }
        }

        Text {
            width: parent.width
            visible: text !== ""
            text: row.field.hint
            color: Theme.muted
            font.pixelSize: 13
            font.family: Theme.text
            wrapMode: Text.WordWrap
        }
    }
}

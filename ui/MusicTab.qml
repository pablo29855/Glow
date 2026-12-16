import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ColumnLayout {
    id: tab
    property bool fine: false
    signal fineToggled()
    spacing: 18

    Rectangle {   // the music reaction is off in Sistema: say so here, where it is missed
        visible: !backend.values.MUSIC
        Layout.fillWidth: true
        implicitHeight: notice.implicitHeight + 28
        radius: 9
        color: Theme.surface
        border.color: Theme.line
        RowLayout {
            id: notice
            x: 16
            y: 14
            width: parent.width - 32
            spacing: 16
            Text {
                Layout.fillWidth: true
                text: "La reacción a la música está apagada. Los ajustes de esta pestaña no se notarán hasta encenderla."
                color: Theme.ink
                font.pixelSize: 15
                font.family: Theme.text
                wrapMode: Text.WordWrap
            }
            Btn { text: "Encender"; onClicked: backend.change("MUSIC", true) }
        }
    }

    Cols {
        Layout.fillWidth: true
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.alignment: Qt.AlignTop
            spacing: 0
            Heading { text: "Estéreo" }
            GlowSlider { key: "STEREO" }
            SettingRow { title: "Probar los lados"; hint: "Enciende un lado a la vez para confirmar el orden de tus pantallas" }
            Segmented {
                label: "Probar los lados"
                options: [{ value: -1, text: "Izquierda" }, { value: 0, text: "Centro" },
                          { value: 1, text: "Derecha" }, { value: 2, text: "Canción" }]
                value: backend.side
                onPicked: v => backend.setSide(v)
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.alignment: Qt.AlignTop
            spacing: 0
            Heading { text: "Golpe" }
            GlowSlider { key: "SURGE_THICKNESS" }
            GlowSlider { key: "WHITE_HOT" }
            GlowSlider { key: "BEAT_FLOOR" }
        }
    }

    AbstractButton {
        id: more
        Layout.topMargin: 0
        focusPolicy: Qt.StrongFocus
        implicitHeight: 44
        implicitWidth: summary.implicitWidth
        text: "Ajustes finos"
        Accessible.role: Accessible.ButtonDropDown
        onClicked: tab.fineToggled()
        contentItem: Text {
            id: summary
            text: (tab.fine ? "▾  " : "▸  ") + more.text
            color: Theme.ink
            font.weight: Font.DemiBold
            font.pixelSize: 15
            font.family: Theme.text
            verticalAlignment: Text.AlignVCenter
        }
        background: Item { FocusRing { shown: more.visualFocus; cornerRadius: 4 } }
    }
    Cols {
        visible: tab.fine
        Layout.fillWidth: true
        Repeater {
            model: ["KICK_JUMP", "BEAT_SPEED", "TREBLE_SPEED", "BEAT_SENSITIVITY", "BEAT_DECAY",
                    "ATTACK", "RELEASE", "MUSIC_RMS_ON", "MUSIC_HOLD"]
            GlowSlider { required property string modelData; key: modelData }
        }
    }
}

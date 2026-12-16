import QtQuick
import QtQuick.Controls.Basic

// On/off. The knob slides; the track turns ink when on. `on` is the truth (from the
// backend); a click asks with `flipped` and the switch follows `on` again, so a
// refused change (the last animation) springs back.
Switch {
    id: control
    property bool on: false
    signal flipped(bool wanted)
    checked: on
    onToggled: {
        const wanted = checked
        flipped(wanted)
        checked = Qt.binding(() => control.on)
    }
    padding: 0
    spacing: 0
    implicitWidth: 44
    implicitHeight: 26
    focusPolicy: Qt.StrongFocus

    indicator: Rectangle {
        implicitWidth: 44
        implicitHeight: 26
        radius: 13
        color: control.checked ? Theme.ink : Theme.switchOff
        Behavior on color { ColorAnimation { duration: Theme.quick } }

        Rectangle {
            width: 18
            height: 18
            radius: 9
            y: 4
            x: control.checked ? 22 : 4
            color: control.checked ? Theme.surface : "#FFFFFF"
            Behavior on x { NumberAnimation { duration: Theme.quick; easing.type: Easing.OutCubic } }
        }
        FocusRing { shown: control.visualFocus; cornerRadius: 13 }
    }
    contentItem: Item {}
    background: Item {}
}

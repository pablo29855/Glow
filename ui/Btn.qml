import QtQuick
import QtQuick.Controls.Basic

// Main button (ink) or, with `quiet`, the secondary one (surface with a line).
Button {
    id: control
    property bool quiet: false
    padding: 0
    leftPadding: 16
    rightPadding: 16
    implicitHeight: 40
    focusPolicy: Qt.StrongFocus

    contentItem: Text {
        text: control.text
        font: control.font
        color: control.quiet ? Theme.ink : Theme.surface
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignHCenter
    }
    background: Rectangle {
        radius: 9
        color: control.quiet ? Theme.surface : Theme.ink
        border.width: control.quiet ? 1 : 0
        border.color: Theme.line
        opacity: control.down ? 0.85 : 1
        FocusRing { shown: control.visualFocus; cornerRadius: 9 }
    }
}

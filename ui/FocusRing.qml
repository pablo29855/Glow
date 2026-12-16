import QtQuick

// The keyboard focus outline: 2 px, 3 px away from the control, only for keyboard focus.
Rectangle {
    property bool shown: false
    property real cornerRadius: 0
    anchors.fill: parent
    anchors.margins: -5
    radius: cornerRadius + 5
    color: "transparent"
    border.width: 2
    border.color: Theme.ink
    visible: shown
}

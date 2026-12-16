import QtQuick
import QtQuick.Controls.Basic

// One choice among a few. options: [{value, text}]. Arrows move and choose; Tab leaves.
Rectangle {
    id: seg
    property var options: []
    property var value
    property string label: ""          // for screen readers
    signal picked(var value)

    implicitWidth: row.implicitWidth + 6
    implicitHeight: row.implicitHeight + 6
    radius: 10
    color: Theme.track
    Accessible.role: Accessible.Grouping
    Accessible.name: label

    function choose(i) {
        if (i < 0 || i >= options.length)
            return
        seg.picked(options[i].value)
        const button = buttons.itemAt(i)
        if (button)
            button.forceActiveFocus(Qt.TabFocusReason)
    }

    Row {
        id: row
        x: 3
        y: 3
        Repeater {
            id: buttons
            model: seg.options
            delegate: Button {
                id: choice
                required property var modelData
                required property int index
                readonly property bool on: String(modelData.value) === String(seg.value)
                text: modelData.text
                checkable: false
                focusPolicy: Qt.StrongFocus
                padding: 0
                leftPadding: 15
                rightPadding: 15
                implicitHeight: 36
                Accessible.checkable: true
                Accessible.checked: on
                onClicked: seg.picked(modelData.value)
                Keys.onLeftPressed: seg.choose(index - 1)
                Keys.onRightPressed: seg.choose(index + 1)
                contentItem: Text {
                    text: choice.text
                    font: choice.font
                    color: choice.on ? Theme.ink : Theme.muted
                    verticalAlignment: Text.AlignVCenter
                    horizontalAlignment: Text.AlignHCenter
                }
                background: Rectangle {
                    radius: 8
                    color: choice.on ? Theme.surface : "transparent"
                    border.width: choice.on && !Theme.dark ? 1 : 0
                    border.color: "#14000000"
                    FocusRing { shown: choice.visualFocus; cornerRadius: 8 }
                }
            }
        }
    }
}

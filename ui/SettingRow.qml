import QtQuick
import QtQuick.Layouts

// A named setting with a hint on the left and its control (the child) on the right.
Item {
    id: row
    property string title
    property string hint
    default property alias control: slot.data
    Layout.fillWidth: true
    Layout.preferredWidth: 1
    implicitHeight: Math.max(texts.implicitHeight, slot.childrenRect.height) + 20

    Column {
        id: texts
        y: 10
        width: parent.width - slot.childrenRect.width - 14
        Text {
            width: parent.width
            text: row.title
            color: Theme.ink
            font.weight: Font.DemiBold
            font.pixelSize: 15
            font.family: Theme.text
            wrapMode: Text.WordWrap
        }
        Text {
            width: parent.width
            visible: text !== ""
            text: row.hint
            color: Theme.muted
            font.pixelSize: 13
            font.family: Theme.text
            wrapMode: Text.WordWrap
        }
    }
    Item {
        id: slot
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        width: childrenRect.width
        height: childrenRect.height
    }
}

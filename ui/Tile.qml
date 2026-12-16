import QtQuick
import QtQuick.Controls.Basic

// A look to pick: thumbnail, name and description. Animates while chosen, hovered or focused.
AbstractButton {
    id: tile
    property string title
    property string hint
    property bool chosen: false
    property var look: glowState
    property var modes: glowState.modes
    property real reserve: 0           // room kept free right of the name (a switch)
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true
    implicitHeight: thumb.height + 10 + name.implicitHeight + about.implicitHeight + 4   // 22 px between rows
    Accessible.name: title
    Accessible.checked: chosen

    contentItem: Item {
        GlowThumb {
            id: thumb
            width: tile.width
            height: Math.round(tile.width * 9 / 16)
            look: tile.look
            modes: tile.modes
            live: tile.chosen || tile.hovered || tile.visualFocus
            Rectangle {   // outline: ink when chosen, muted on hover
                anchors.fill: parent
                anchors.margins: -5
                radius: 8
                color: "transparent"
                border.width: 2
                border.color: tile.chosen || tile.visualFocus ? Theme.ink : tile.hovered ? Theme.muted : "transparent"
                Behavior on border.color { ColorAnimation { duration: Theme.quick } }
            }
        }
        Text {
            id: name
            y: thumb.height + 10
            width: tile.width - tile.reserve
            text: tile.title
            elide: Text.ElideRight
            color: Theme.ink
            font.weight: Font.DemiBold
            font.pixelSize: 15
            font.family: Theme.text
        }
        Text {
            id: about
            y: name.y + name.height
            width: tile.width
            text: tile.hint
            wrapMode: Text.WordWrap
            color: Theme.muted
            font.pixelSize: 13
            font.family: Theme.text
        }
    }
    background: Item {}
}

import QtQuick
import QtQuick.Layouts

ColumnLayout {
    spacing: 18

    Note {
        text: "Las encendidas se ven a la vez: su luz se suma en el borde. Toca una miniatura para usar solo esa."
        font.pixelSize: 15
    }

    TileGrid {
        Repeater {
            model: backend.modeList
            Item {
                id: cell
                required property var modelData
                readonly property bool on: backend.values.MODES_ON.indexOf(modelData.key) >= 0
                width: parent ? parent.cell : 168
                implicitHeight: tile.implicitHeight
                Tile {
                    id: tile
                    width: parent.width
                    title: cell.modelData.name
                    hint: cell.modelData.hint
                    modes: [cell.modelData.index]
                    chosen: cell.on
                    reserve: 50
                    Accessible.name: "Usar solo " + cell.modelData.name
                    onClicked: backend.soloMode(cell.modelData.key)
                }
                Switch2 {
                    anchors.right: parent.right
                    y: Math.round(cell.width * 9 / 16) + 9
                    on: cell.on
                    Accessible.name: cell.modelData.name
                    onFlipped: backend.toggleMode(cell.modelData.key)
                }
            }
        }
    }

    Cols {
        Layout.fillWidth: true
        Layout.topMargin: 6
        GlowSlider { key: "SPEED" }
    }
}

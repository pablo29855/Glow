import QtQuick
import QtQuick.Layouts

// Tiles at least 168 px wide, as many per row as fit. Children: width: parent.cell
Flow {
    readonly property int cols: Math.max(1, Math.floor((width + spacing) / (168 + spacing)))
    readonly property real cell: Math.floor((width - spacing * (cols - 1)) / cols)
    Layout.fillWidth: true
    spacing: 18
}

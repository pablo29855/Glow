import QtQuick
import QtQuick.Layouts

// Two columns of settings when there is room (400 px each), one otherwise.
GridLayout {
    columns: width >= 856 ? 2 : 1
    columnSpacing: 56
    rowSpacing: 4
    uniformCellWidths: true
}

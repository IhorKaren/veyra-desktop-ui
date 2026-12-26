import QtQuick
import QtQuick.Layouts

// Columns depend on the space assigned to the editor, including the scroll
// gutter and any controller panel. Keep a single set of live controls.
GridLayout {
    property int maxColumns: 3
    property int columnFloor: 350
    property real singleSpacing: 6
    Layout.fillWidth: true
    Layout.minimumWidth: 0
    columns: Theme.studio ? Math.max(1, Math.min(maxColumns, Math.floor(width / columnFloor))) : 1
    uniformCellWidths: columns > 1
    columnSpacing: columns > 1 ? 12 : 0
    rowSpacing: Theme.studio ? 3 : singleSpacing
}

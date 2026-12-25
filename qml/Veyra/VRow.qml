import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
Item {
    id: row
    // Marker for Keyboard.js rowLabel(): controls take their accessible name
    // from the row they sit in.
    readonly property bool isRow: true
    property string label: ""
    property string hint: ""
    property color hintColor: Theme.t3
    property string value: ""
    // Narrow panels with a wide control (导出 输出设置): the hint runs under the
    // whole row instead of being squeezed beside the control.
    property bool hintBelow: false
    // Width left for the label and hint beside the control.
    readonly property real textRoom: width - slot.visibleControlWidth - (value.length ? 52 : 0) - 12
    // Narrow effect editors put the number on the title line and give the
    // rail its own row. A wide preferences page keeps the horizontal layout.
    readonly property bool railBelow: Theme.studio && width < 500 && !!valueSlider && !!value.length
    readonly property bool helpOnHover: Theme.studio && width < 500 && !hintBelow && enabled
                                         && hintColor === Theme.t3 && hint.length > 0 && label.length > 0
    readonly property bool stacked: !railBelow && width > 0 && textRoom < Math.min(170, labelMetrics.advanceWidth(label))
    // Longer translations widen the control; a long hint left beside it would be
    // squeezed into a narrow column, so it also runs under the row then.
    readonly property bool hintUnder: !helpOnHover && hint.length > 0 && (hintBelow
        || (width > 0 && !stacked && textRoom < 160 && hintMetrics.advanceWidth(hint) > textRoom * 2))
    FontMetrics { id: labelMetrics; font.family: Theme.fontUi; font.pixelSize: Theme.fsBody }
    FontMetrics { id: hintMetrics; font.family: Theme.fontUi; font.pixelSize: 11 }
    default property alias control: slot.data
    // The row's slider, when its control is one (typed values beside the number).
    readonly property Item valueSlider: {
        for (let i = 0; i < slot.children.length; ++i) {
            const c = slot.children[i]
            if (c && c.commitValue !== undefined && c.inputDecimals !== undefined) return c
        }
        return null
    }

    // The layout reads Layout.preferredHeight. `height` is deliberately NOT set: a
    // layout-managed item that sets its own height is undefined behaviour, and this
    // row is only ever placed inside a layout.
    // A hint that wraps (narrow panels) grows the row instead of running into
    // the next one.
    implicitHeight: Math.max(Theme.rowMinHeight, mainRow.implicitHeight + (Theme.studio ? 4 : 8))
        + (hintUnder ? belowHint.implicitHeight + 6 : 0)
    Layout.preferredHeight: implicitHeight
    Layout.fillWidth: true
    Rectangle {
        visible: Theme.studio && row.width >= 500 && rowHover.hovered
        anchors.fill: parent
        anchors.leftMargin: -4; anchors.rightMargin: -4
        color: Theme.tint(.035)
        radius: Theme.rCtl
    }
    HoverHandler { id: rowHover; enabled: Theme.studio && row.width >= 500 }
    GridLayout {
        id: mainRow
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        columns: row.stacked || row.railBelow ? 2 : 3
        columnSpacing: Theme.studio ? 8 : 12
        rowSpacing: row.railBelow ? 0 : Theme.studio ? 3 : 6
        ColumnLayout {
            id: textColumn
            Layout.row: 0
            Layout.column: 0
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.columnSpan: row.stacked ? 2 : 1
            spacing: 2
            // fillWidth here too: without a hint the label is the column's only child,
            // and a layout with no filling child cannot grow, which left the control
            // beside the label instead of at the row's right edge.
            // Grow the row for long labels instead of hiding translated text.
            StudioParameterLabel {
                slider: row.valueSlider
                help: row.helpOnHover ? row.hint : ""
                Layout.fillWidth: true; Layout.minimumWidth: 0
                text: row.label; color: Theme.studio && width >= 350 ? Theme.t1 : Theme.t2
                font.family: Theme.fontUi; font.pixelSize: Theme.fsBody; wrapMode: Text.Wrap
            }
            Text {
                visible: row.hint.length > 0 && !row.hintUnder && !row.helpOnHover
                text: row.hint
                color: row.hintColor
                font.family: Theme.fontUi
                font.pixelSize: 11
                wrapMode: Text.Wrap
                Layout.fillWidth: true
            }
        }
        Item {
            id: slot
            readonly property bool studioResetHost: true
            readonly property bool stretchRail: row.railBelow
            Layout.row: row.stacked || row.railBelow ? 1 : 0
            Layout.column: row.stacked || row.railBelow ? 0 : 1
            Layout.columnSpan: row.railBelow ? 2 : 1
            Layout.fillWidth: row.railBelow
            Layout.minimumWidth: row.railBelow ? 0 : visibleControlWidth
            // Ignore alternative hidden controls and layout-assigned x positions.
            readonly property real visibleControlWidth: {
                let w = 0
                for (let i = 0; i < children.length; ++i) {
                    const c = children[i]
                    if (c && c.visible) w = Math.max(w, c.implicitWidth > 0 ? c.implicitWidth : c.width)
                }
                return w
            }
            implicitHeight: childrenRect.height
            Layout.preferredWidth: row.railBelow ? 0 : visibleControlWidth
            Layout.preferredHeight: childrenRect.height
        }
        // A row whose control is a slider: its number can be clicked and typed.
        VSliderValue {
            Layout.row: row.stacked ? 1 : 0
            Layout.column: row.stacked || row.railBelow ? 1 : 2
            visible: row.value.length > 0
            text: row.value
            slider: row.valueSlider
            Layout.minimumWidth: 40
        }
    }
    Text {
        id: belowHint
        visible: row.hintUnder
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: mainRow.bottom
        anchors.topMargin: 6
        text: row.hint
        color: row.hintColor
        font.family: Theme.fontUi
        font.pixelSize: 11
        wrapMode: Text.WordWrap
    }
}

import QtQuick

// Workspace coordinates exclude the title bar and controller inset.
// Only visibility preferences change on click. Automatic folding is reversible.
QtObject {
    id: layout
    required property int availableWidth
    required property int availableHeight
    property int sidebar: 2 // hidden, icons, expanded
    property bool panel: true
    property bool bottom: false
    property bool chain: true
    property int rightSize: 360
    property int bottomSize: 246
    property bool timeline: false
    readonly property int playbackHeight: timeline ? (stageWidth < 540 ? 68 : 34) : 0

    readonly property int statusHeight: availableHeight >= 145 ? 30 : 0
    readonly property int toolbarHeight: 36
    readonly property int headerHeight: 34
    readonly property int footerHeight: dockOpen && !dockBelow && dock.height >= 240 ? 36 : 0
    readonly property int workHeight: Math.max(0, availableHeight - statusHeight)
    readonly property int rightLimit: Math.min(640, availableWidth - 360)
    readonly property int bottomLimit: workHeight - toolbarHeight - (timeline ? 68 : 0) - 80
    readonly property bool dockBelow: bottom ? bottomLimit >= 165 || rightLimit < 320 : rightLimit < 320
    readonly property bool dockOpen: panel && (dockBelow ? bottomLimit >= 165 : workHeight >= 165)
    readonly property int rightWidth: dockOpen && !dockBelow ? Math.min(rightLimit, Math.max(320, rightSize)) : 0
    readonly property int bottomHeight: dockOpen && dockBelow ? Math.min(bottomLimit, Math.max(165, bottomSize)) : 0
    readonly property int stageHeight: workHeight - bottomHeight
    readonly property int railRoom: availableWidth - rightWidth - 320
    readonly property int railWidth: sidebar === 2 && railRoom >= 182 ? 182 : sidebar > 0 && railRoom >= 40 ? 40 : 0
    readonly property int stageWidth: Math.max(1, availableWidth - railWidth - rightWidth)
    readonly property int chainHeight: chain && stageHeight - toolbarHeight - playbackHeight >= 136 ? 64 : 0
    readonly property rect video: Qt.rect(railWidth, 0, stageWidth,
        Math.max(1, stageHeight - chainHeight - toolbarHeight - playbackHeight))
    readonly property rect dock: dockBelow ? Qt.rect(0, stageHeight, availableWidth, bottomHeight)
        : Qt.rect(availableWidth - rightWidth, 0, rightWidth, workHeight)
    function restore() {
        sidebar = 2
        panel = true
        chain = true
        bottom = false
        rightSize = 360
        bottomSize = 246
    }
}

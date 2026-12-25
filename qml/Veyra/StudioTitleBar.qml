// Desktop chrome only. The window and the native video host remain owned by Main.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: bar
    objectName: "studio-titlebar"
    required property var player
    required property string currentPage
    property bool maximized: false
    property bool controllerAvailable: false
    property bool controllerOpen: false
    property bool originalControls: false
    property var proController: null
    readonly property bool inStudio: currentPage === "pro" && !nodes && !!proController
    readonly property int countdown: proController?.studioCountdown || 0
    readonly property bool showTools: inStudio && width >= 700
    readonly property var tools: [
        { label: "Screenshot", action: "shot", disabled: !player.hasSource },
        { label: player.recording ? "Stop recording" : countdown ? "Cancel countdown" : "Record",
          action: "record", disabled: !player.hasSource || !!player.recordingState?.finishing },
        { label: player.recordingState?.paused ? "Resume recording" : "Pause recording",
          action: "pause", disabled: !player.recording },
        { label: "Instant replay", action: "replay", checked: !!player.replayEnabled },
        { label: "Save replay", action: "saveReplay", disabled: !player.replayEnabled ||
          !player.replayState?.seconds || !!player.replayState?.saving },
        { label: "Virtual camera", action: "camera", checked: !!player.virtualCameraEnabled },
        { label: "Recording settings…", section: "record" },
        { sep: true },
        { label: "Auto tune…", dialog: "autotune" },
        { label: "Node editor…", action: "node" }
    ]
    signal requestWorkspace(string command)
    signal requestPage(string page)
    signal requestDialog(string key)
    signal requestSection(string key)
    signal requestController()
    signal requestDiagnostics()
    signal requestGuide()
    signal requestMove()
    signal requestMinimize()
    signal requestMaximize()
    signal requestClose()

    implicitHeight: 34
    color: Qt.tint(Theme.studioSurface, Qt.rgba(0, 0, 0, Theme.light ? .02 : .23))
    readonly property bool narrow: width < 550
    readonly property bool nodes: player.nodeMode === 1
    readonly property string activePreset: Theme.presetLabel(player)
    readonly property bool applying: bar.visible && player.applying === true && player.running === true
    Timer {
        id: applyDelay
        interval: 160
        running: bar.applying
        onTriggered: applyStatus.visible = bar.applying
    }
    onApplyingChanged: if (!applying) applyStatus.visible = false
    readonly property var pages: [
        { label: "Home", page: "home" }, { label: "Studio", page: "pro" },
        { label: "Cinema", page: "min" }, { label: "Export", page: "exp" },
        { label: "Settings", page: "set" }
    ]
    readonly property var commands: ({
        file: [
            { label: "Open file…", icon: "folder", action: "file" },
            { label: "Open network stream…", icon: "cast", action: "network" },
            { sep: true },
            { label: "Capture card…", action: "capture" },
            { label: "Screen capture…", action: "screen" },
            { label: "PS5 / PS4 Remote Play…", action: "ps5" },
            { label: "PC streaming…", action: "moonlight" },
            { label: "Xbox streaming…", action: "xbox" },
            { sep: true },
            { label: "Export", page: "exp" }, { label: "Settings", page: "set" }
        ].filter(o => (o.action !== "xbox" || !!player.xbox) && (o.action !== "moonlight" || !!player.moonlight))
          .concat(inStudio && !showTools ? [{sep:true}].concat(tools) : []),
        tools: bar.tools,
        view: pages.map(o => ({ label: o.label, page: o.page, checked: o.page === currentPage }))
                   .concat(controllerAvailable ? [{ label: "Controller", action: "controller", checked: controllerOpen }] : [])
                   .concat(currentPage === "pro" && !nodes ? [
                       { sep: true },
                       { label: "Restore Studio layout", workspace: "restore" },
                       { label: "Original controls", workspace: "original", checked: originalControls }
                   ] : []),
        help: [
            { label: "Capture guide", action: "guide" }, { label: "Keyboard shortcuts", section: "keys" },
            { label: "Performance diagnostics", action: "diagnostics" },
            { label: "Components and licenses", section: "comp" }, { label: "About Veyra", section: "about" }
        ]
    })
    function presetCommands() {
        const scenes = nodes ? [] : (player.scenarioPresets || []).map(s => ({
            label: s.label, note: s.note, scenario: s.id
        }))
        const saved = (player.presets || []).filter(p => p.nodeMode === nodes)
            .map(p => ({ label: p.name, note: p.note, tag: p.builtin ? "Built-in" : "",
                         checked: p.name === bar.activePreset, preset: p.index }))
        return scenes.concat(saved, [{ sep: true }, { label: "Save as…", dialog: "save" },
                                     { label: "Manage presets…", dialog: "manage" }])
    }
    function run(o) {
        if (o.workspace) { requestWorkspace(o.workspace); return }
        if (o.page) { requestPage(o.page); return }
        if (o.dialog) { requestDialog(o.dialog); return }
        if (o.section) { requestSection(o.section); return }
        if (o.preset !== undefined) { player.applyPresetIndex(o.preset); return }
        if (o.scenario !== undefined) { player.applyScenarioPreset(o.scenario); return }
        switch (o.action) {
        case "node": proController.chooseMode(1); break
        case "record": proController.toggleRecording(); break
        case "pause": if (player.recording) player.setRecordingPaused(!player.recordingState.paused); break
        case "camera": player.setVirtualCameraEnabled(!player.virtualCameraEnabled); break
        case "replay": player.setPreference("replayEnabled", !player.replayEnabled); break
        case "saveReplay": if (player.replayEnabled && !player.replayState.saving && player.replayState.seconds > 0)
                               player.saveReplay("pro-button")
                           break
        case "shot": if (player.hasSource) player.takeScreenshot(); break
        case "file": player.openFileDialog(); break
        case "network": player.openNetworkDialog(); break
        case "capture": player.openCaptureDialog(); break
        case "screen": player.openScreenCaptureDialog(); break
        case "ps5": player.openPs5Dialog(); break
        case "moonlight": player.openMoonlightDialog(); break
        case "xbox": player.openXboxDialog(); break
        case "controller": requestController(); break
        case "guide": requestGuide(); break
        case "diagnostics": requestDiagnostics(); break
        }
    }
    VMenu {
        id: popup
        objectName: "studio-menu"
        // Keep every title button reachable even at minimum window height.
        height: Math.max(1, Math.min(implicitHeight, (parent ? parent.height : 640) - bar.height - 16))
        pickDelay: 0
        exit: Transition {
            NumberAnimation { property: "opacity"; to: 0; duration: Theme.d(60) }
        }
        onPicked: (i, o) => bar.run(o)
    }
    onVisibleChanged: if (!visible && popup.visible) popup.close()

    component ChromeButton: AbstractButton {
        id: button
        property bool closeButton: false
        hoverEnabled: true
        focusPolicy: Qt.StrongFocus
        Layout.preferredHeight: 24
        implicitWidth: implicitContentWidth + (bar.narrow ? 8 : 18)
        Accessible.name: text
        background: Rectangle {
            radius: button.closeButton ? 0 : 3
            color: button.hovered || button.down || button.visualFocus
                 ? (button.closeButton ? "#c42b1c" : Theme.tint(.11)) : "transparent"
        }
        contentItem: Text {
            text: button.text
            font.family: Theme.fontUi
            font.pixelSize: 12
            color: Theme.t1
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 6
        spacing: 0
        ChromeButton {
            objectName: "studio-home"
            text: "Veyra"
            visible: !bar.narrow
            onClicked: bar.requestPage("home")
        }
        Repeater {
            model: bar.showTools ? ["File", "View", "Presets", "Tools", "Help"] : ["File", "View", "Presets", "Help"]
            delegate: ChromeButton {
                required property string modelData
                objectName: "studio-" + modelData.toLowerCase()
                text: modelData
                onClicked: {
                    popup.items = modelData === "Presets" ? bar.presetCommands() : bar.commands[modelData.toLowerCase()]
                    popup.openAt(this, "down")
                }
            }
        }
        Rectangle {
            visible: !bar.narrow
            implicitWidth: 1; implicitHeight: 15
            Layout.leftMargin: 10
            Layout.rightMargin: 14
            color: Theme.stroke2
        }
        Item {
            id: grip
            objectName: "studio-drag"
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 0
            clip: true
            RowLayout {
                anchors.fill: parent
                spacing: 8
                Text {
                    Layout.preferredWidth: Math.min(implicitWidth, grip.width * .45)
                    Layout.minimumWidth: 0
                    Layout.fillWidth: !titlePreset.visible
                    visible: !bar.narrow && (!titlePreset.visible || grip.width >= 360)
                    elide: Text.ElideMiddle
                    font.family: Theme.fontUi
                    font.pixelSize: 12
                    color: Theme.t2
                    textFormat: Text.PlainText
                    text: bar.player.sourceName || "Veyra Studio"
                }
                VIcon {
                    visible: titlePreset.visible
                    name: "layers"; size: 13; color: Theme.accent
                }
                Text {
                    id: titlePreset
                    objectName: "studio-title-preset"
                    Layout.minimumWidth: 0
                    Layout.fillWidth: true
                    visible: bar.inStudio && !bar.narrow && !!text
                    text: bar.activePreset
                    font.family: Theme.fontUi
                    font.pixelSize: 12
                    color: Theme.t1
                    textFormat: Text.PlainText
                    elide: Text.ElideMiddle
                }
            }
            DragHandler {
                target: null
                enabled: !bar.maximized
                onActiveChanged: if (active) bar.requestMove()
            }
            TapHandler { onDoubleTapped: bar.requestMaximize() }
        }
        Row {
            id: applyStatus
            objectName: "studio-applying"
            visible: false
            Layout.leftMargin: 6
            Layout.rightMargin: 8
            spacing: 6
            Accessible.role: Accessible.Indicator
            Accessible.name: "Applying picture settings"
            VSpinner { size: 12; color: Theme.accent; anchors.verticalCenter: parent.verticalCenter }
            Text {
                visible: bar.width >= 640
                text: "Applying…"
                font.family: Theme.fontUi
                font.pixelSize: 11
                color: Theme.t2
            }
        }
        StudioButton {
            visible: bar.inStudio && (!!bar.player.recording || bar.countdown > 0)
            text: bar.countdown ? String(bar.countdown) : "●"
            ink: Theme.err
            hint: bar.countdown ? "Cancel countdown" : "Stop recording"
            onClicked: bar.proController.toggleRecording()
        }
        StudioCompare {
            player: bar.player
            visible: Theme.studio && bar.currentPage === "pro" && !bar.nodes
            Layout.rightMargin: 6
        }
        Repeater {
            model: ["min", "max", "close"]
            delegate: ChromeButton {
                id: ctl
                required property string modelData
                objectName: "studio-window-" + modelData
                Layout.preferredWidth: bar.narrow ? 34 : 46
                Layout.preferredHeight: bar.height
                closeButton: modelData === "close"
                text: closeButton ? "Close" : modelData === "min" ? "Minimize" : bar.maximized ? "Restore" : "Maximize"
                contentItem: Item {
                    Rectangle {
                        visible: ctl.modelData === "max" && bar.maximized
                        anchors.centerIn: parent
                        anchors.horizontalCenterOffset: 1
                        anchors.verticalCenterOffset: -1
                        width: 9; height: 9
                        border.color: Theme.t1
                        color: "transparent"
                    }
                    Rectangle {
                        visible: ctl.modelData === "max"
                        readonly property bool restore: bar.maximized
                        anchors.centerIn: parent
                        anchors.horizontalCenterOffset: restore ? -1 : 0
                        anchors.verticalCenterOffset: restore ? 1 : 0
                        width: restore ? 9 : 10
                        height: width
                        border.color: Theme.t1
                        color: bar.color
                    }
                    Repeater {
                        model: ctl.closeButton ? 2 : ctl.modelData === "min" ? 1 : 0
                        Rectangle {
                            required property int index
                            anchors.centerIn: parent
                            width: ctl.closeButton ? 13 : 10
                            height: 1
                            rotation: ctl.closeButton ? (index === 0 ? 45 : -45) : 0
                            color: ctl.closeButton && ctl.hovered ? "white" : Theme.t1
                        }
                    }
                }
                onClicked: {
                    if (modelData === "min") bar.requestMinimize()
                    else if (modelData === "max") bar.requestMaximize()
                    else bar.requestClose()
                }
            }
        }
    }
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.stroke }
}

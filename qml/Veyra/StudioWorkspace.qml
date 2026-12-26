import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: space
    required property var player
    required property StudioLayout geometryModel
    required property string tab
    required property var orderedChain
    required property int selectedEffect
    readonly property StudioLayout g: geometryModel
    readonly property bool compact: g.railWidth < 150
    readonly property var presets: (player.presets || []).filter(p => p.nodeMode === false)
    readonly property string activePreset: Theme.presetLabel(player)
    signal pageRequested(string page)
    signal dialogRequested(string key)
    signal tabRequested(string tab)
    signal nodeRequested(var node)
    signal fullscreenRequested()
    signal diagnosticsRequested()
    signal resetRequested()
    signal sourcesRequested(Item anchor)
    signal audioRequested(Item anchor)
    signal captionsRequested(Item anchor)

    component Rule: Rectangle { color: Theme.stroke2; height: 1 }
    component Heading: Text {
        color: Theme.t1
        font.family: Theme.fontUi
        font.pixelSize: 12
        font.weight: Font.DemiBold
        verticalAlignment: Text.AlignVCenter
    }
    Rectangle {
        id: rail
        objectName: "studio-sidebar"
        visible: width > 0
        width: space.g.railWidth; height: space.g.stageHeight
        clip: true
        color: Theme.studioSurface
        Rule { width: 1; height: parent.height; anchors.right: parent.right }
        Column {
            width: parent.width - 12; x: 6
            Row {
                height: 34
                Heading {
                    width: rail.width - 64; height: 34; leftPadding: 6
                    visible: !space.compact
                    text: "Sources"
                }
                StudioButton {
                    id: source
                    objectName: "studio-add-source"
                    anchors.verticalCenter: parent.verticalCenter
                    glyph: "plus"; hint: "Open source"
                    onClicked: space.sourcesRequested(source)
                }
                StudioButton {
                    objectName: "studio-collapse"
                    visible: !space.compact
                    anchors.verticalCenter: parent.verticalCenter
                    glyph: "left"; hint: "Collapse sidebar"
                    onClicked: space.g.sidebar = 1
                }
            }
            StudioButton {
                objectName: "studio-capture"
                width: parent.width; height: 34
                selected: space.player.isCapture
                leading: true
                glyph: "gamepad"
                readonly property string device: space.player.captureDeviceLabel || "Capture card"
                text: space.compact ? "" : device
                hint: "Capture settings · " + device
                onClicked: space.player.openCaptureDialog()
            }
            StudioButton {
                objectName: "studio-open"
                width: parent.width; height: 30; leading: true
                glyph: "folder"; hint: "Open file"
                text: space.compact ? "" : hint
                onClicked: space.player.openFileDialog()
            }
            Rule { width: parent.width }
            Row {
                height: 34
                Heading {
                    visible: !space.compact
                    width: rail.width - 38; leftPadding: 6; height: 34
                    text: "Presets"
                }
                StudioButton {
                    objectName: "studio-save"
                    glyph: "plus"; hint: "Save preset as…"
                    anchors.verticalCenter: parent.verticalCenter
                    onClicked: space.dialogRequested("save")
                }
            }
        }
        ListView {
            objectName: "studio-presets-list"
            x: 6; y: 134
            width: parent.width - 12
            height: Math.max(0, rail.height - y - railFoot.height)
            model: space.presets
            currentIndex: space.presets.findIndex(p => p.name === space.activePreset)
            highlightMoveDuration: Theme.d(120)
            clip: true; boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: VScrollBar {}
            delegate: StudioButton {
                required property var modelData
                objectName: "studio-preset-" + modelData.index
                width: ListView.view.width; height: 30
                selected: modelData.name === space.activePreset
                Accessible.selected: selected
                glyph: selected ? "check" : "layers"
                leading: true
                text: space.compact ? "" : modelData.name
                hint: modelData.name
                onClicked: space.player.applyPresetIndex(modelData.index)
            }
        }
        Column {
            id: railFoot
            anchors.bottom: parent.bottom
            width: parent.width - 12; x: 6
            Rule { width: parent.width }
            StudioButton {
                objectName: "studio-manage"
                visible: rail.height >= 205
                width: parent.width; height: 30; leading: true
                glyph: "sliders"; hint: "Manage presets"
                text: space.compact ? "" : hint
                onClicked: space.dialogRequested("manage")
            }
            StudioButton {
                objectName: "studio-settings"
                width: parent.width; height: 34; leading: true
                glyph: "settings"; hint: "Settings"
                text: space.compact ? "" : hint
                onClicked: space.pageRequested("set")
            }
        }
    }

    Rectangle {
        id: toolbar
        objectName: "studio-transport"
        x: space.g.video.x
        y: space.g.video.height + space.g.playbackHeight
        width: space.g.stageWidth; height: space.g.toolbarHeight
        color: Theme.studioSurface
        clip: true
        Rule { width: parent.width }
        Rule { width: parent.width; anchors.bottom: parent.bottom }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 5; anchors.rightMargin: 5
            spacing: 3
            StudioButton {
                objectName: "studio-toggle-sidebar"
                glyph: "appwin"; selected: space.g.railWidth > 0
                hint: space.g.sidebar === 1 ? "Expand sidebar" : space.g.sidebar ? "Hide sidebar" : "Show sidebar"
                onClicked: space.g.sidebar = space.g.sidebar === 2 ? 0 : 2
            }
            StudioButton {
                objectName: "studio-pause"
                visible: space.g.playbackHeight === 0 && toolbar.width >= 355
                glyph: space.player.running && !space.player.paused ? "pause" : "play"
                hint: space.player.paused ? "Resume preview" : "Pause preview"
                enabled: space.player.hasSource
                onClicked: space.player.togglePlayPause()
            }
            StudioButton {
                objectName: "studio-mute"
                glyph: space.player.muted || space.player.volume <= 0 ? "volx" : "vol"
                hint: space.player.muted ? "Unmute" : "Mute"
                onClicked: space.player.muted = !space.player.muted
            }
            VSlider {
                id: volume
                objectName: "studio-volume"
                Layout.preferredWidth: toolbar.width < 400 ? 48 : 70
                Layout.preferredHeight: 28
                fullKnobHitArea: true
                from: 0; to: space.player.maximumVolume
                inputScale: 100; inputDecimals: 0
                value: space.player.volume
                onMoved: amount => space.player.volume = amount
            }
            VSliderValue {
                objectName: "studio-volume-value"
                Layout.leftMargin: 5; Layout.preferredWidth: 39
                horizontalAlignment: Text.AlignLeft
                slider: volume; text: Math.round(space.player.volume * 100) + "%"
                pixelSize: 11
            }
            Item { Layout.fillWidth: true; Layout.minimumWidth: 0 }
            StudioButton {
                objectName: "studio-compare-original"
                visible: toolbar.width >= 410
                glyph: "split"; hint: "Compare with original"
                text: toolbar.width >= 600 ? "Compare" : ""
                selected: space.player.compareMode !== 0
                enabled: space.player.hasSource
                onClicked: space.player.toggleCompare()
            }
            StudioButton {
                objectName: "studio-tracks"
                visible: toolbar.width >= 490 && space.g.playbackHeight === 0
                glyph: "music"; hint: "Audio tracks and monitoring"
                onClicked: space.audioRequested(this)
            }
            StudioButton {
                objectName: "studio-subtitles"
                visible: toolbar.width >= 490 && space.g.playbackHeight === 0
                glyph: "cc"; hint: "Subtitles"
                onClicked: space.captionsRequested(this)
            }
            StudioButton {
                objectName: "studio-fullscreen"
                glyph: "max"; hint: "Fullscreen"
                onClicked: space.fullscreenRequested()
            }
            StudioButton {
                objectName: "studio-toggle-chain"
                glyph: "layers"; hint: space.g.chainHeight ? "Hide effect chain" : "Show effect chain"
                selected: space.g.chainHeight > 0
                enabled: space.g.stageHeight - space.g.toolbarHeight - space.g.playbackHeight >= 136
                onClicked: space.g.chain = !space.g.chain
            }
            StudioButton {
                objectName: "studio-toggle-panel"
                glyph: "sliders"; hint: space.g.dockOpen ? "Hide inspector" : "Show inspector"
                selected: space.g.dockOpen
                onClicked: space.g.panel = !space.g.panel
            }
        }
    }

    Rectangle {
        id: strip
        objectName: "studio-chain"
        x: toolbar.x; y: toolbar.y + toolbar.height
        width: toolbar.width; height: space.g.chainHeight
        visible: height > 0
        color: Theme.studioSurface
        Heading { x: 12; height: 28; text: "Effect chain" }
        StudioButton {
            objectName: "studio-hide-chain"
            anchors.right: parent.right; anchors.rightMargin: 6
            glyph: "down"; hint: "Hide effect chain"
            onClicked: space.g.chain = false
        }
        Text {
            visible: space.orderedChain.length === 0
            x: 12; y: 32; color: Theme.t3
            font.family: Theme.fontUi; font.pixelSize: 12
            text: "No effects"
        }
        Flickable {
            id: chainView
            x: 10; y: 28; width: parent.width - 20; height: 34
            clip: true; boundsBehavior: Flickable.StopAtBounds
            contentWidth: nodes.width
            contentHeight: height
            ScrollBar.horizontal: ScrollBar { height: 5 }
            Row {
                id: nodes
                spacing: 6
                Repeater {
                    model: space.orderedChain
                    delegate: Row {
                        required property var modelData
                        required property int index
                        spacing: 6
                        VIcon {
                            visible: index > 0
                            name: "right"; color: Theme.t3; size: 12
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        StudioButton {
                            objectName: "studio-node-" + modelData.index
                            width: Math.max(94, (chainView.width + 24) / Math.max(1, space.orderedChain.length) - 24)
                            height: 25
                            text: modelData.label
                            hint: modelData.label + (modelData.enabled ? "" : " · Off")
                            glyph: modelData.type === "color" ? "palette" : modelData.type === "frame-generation" ? "zap" : "box"
                            selected: space.selectedEffect === modelData.index
                            ink: !modelData.enabled ? Theme.t3 : selected ? Theme.accent : Theme.t1
                            background: Rectangle {
                                color: Theme.tint(.035); radius: 3
                                border.width: 1
                                border.color: parent.selected || parent.hovered || parent.visualFocus ? Theme.accent : Theme.stroke2
                            }
                            onClicked: {
                                space.g.panel = true
                                space.nodeRequested(modelData)
                            }
                        }
                    }
                }
            }
        }
    }

    Rectangle {
        id: dockHead
        objectName: "studio-dock-header"
        visible: space.g.dockOpen
        x: space.g.dock.x; y: space.g.dock.y
        width: space.g.dock.width; height: space.g.headerHeight
        color: Theme.studioSurface
        Rule { width: parent.width; anchors.bottom: parent.bottom }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 4; anchors.rightMargin: 4; spacing: 0
            Repeater {
                model: ["quality", "fg", "color", "audio", "display"]
                delegate: StudioButton {
                    required property string modelData
                    required property int index
                    objectName: "studio-tab-" + modelData
                    Layout.fillHeight: true; Layout.fillWidth: true; Layout.minimumWidth: 26
                    Layout.maximumWidth: 90
                    selected: space.tab === modelData; underline: true
                    hint: ["Effects", "Frame generation", "Color", "Audio", "Display"][index]
                    text: dockHead.width >= 350 ? (index === 1 ? "FG" : hint) : ""
                    glyph: text ? "" : ["sparkles", "zap", "palette", "vol", "monitor"][index]
                    onClicked: space.tabRequested(modelData)
                }
            }
            Item { Layout.fillWidth: true; Layout.minimumWidth: 0 }
            StudioButton {
                objectName: "studio-bottom-save"
                visible: space.g.dockBelow && dockHead.width >= 590
                text: "Save as…"; selected: true
                onClicked: space.dialogRequested("save")
            }
            StudioButton {
                objectName: "studio-bottom-reset"
                visible: space.g.footerHeight === 0
                glyph: "reset"; hint: "Reset all picture settings…"
                onClicked: space.resetRequested()
            }
            StudioButton {
                objectName: "studio-dock-bottom"
                hint: "Dock below"; selected: space.g.dockBelow
                enabled: space.g.bottomLimit >= 165
                glyph: "appwin"; rotation: 180
                onClicked: space.g.bottom = true
            }
            StudioButton {
                objectName: "studio-dock-right"
                hint: "Dock right"; selected: !space.g.dockBelow
                enabled: space.g.rightLimit >= 320
                glyph: "appwin"; rotation: 90
                onClicked: space.g.bottom = false
            }
            StudioButton {
                objectName: "studio-hide-panel"
                hint: "Hide inspector"; glyph: space.g.dockBelow ? "down" : "right"
                onClicked: space.g.panel = false
            }
        }
    }
    Rectangle {
        visible: space.g.footerHeight > 0
        x: space.g.dock.x; y: dockFoot.y
        width: space.g.dock.width; height: space.g.footerHeight
        color: Theme.studioSurface
        Rule { width: parent.width }
    }
    RowLayout {
        id: dockFoot
        objectName: "studio-dock-footer"
        visible: space.g.footerHeight > 0
        x: space.g.dock.x + 8
        y: space.g.workHeight - height
        width: space.g.dock.width - 16
        height: space.g.footerHeight
        spacing: 6
        StudioButton {
            objectName: "studio-save-as"
            Layout.fillWidth: true
            selected: true
            text: "Save as…"
            onClicked: space.dialogRequested("save")
        }
        StudioButton {
            objectName: "studio-reset-all"
            glyph: "reset"; hint: "Reset all picture settings…"
            onClicked: space.resetRequested()
        }
    }
    MouseArea {
        id: resize
        objectName: "studio-resize"
        visible: space.g.dockOpen
        x: space.g.dock.x; y: space.g.dock.y
        width: space.g.dockBelow ? space.g.dock.width : 5
        height: space.g.dockBelow ? 5 : space.g.dock.height
        cursorShape: space.g.dockBelow ? Qt.SplitVCursor : Qt.SplitHCursor
        hoverEnabled: true; preventStealing: true
        property point origin
        property int startSize
        onPressed: mouse => {
            origin = mapToItem(space, mouse.x, mouse.y)
            startSize = space.g.dockBelow ? space.g.bottomHeight : space.g.rightWidth
        }
        onPositionChanged: mouse => {
            if (!pressed) return
            const p = mapToItem(space, mouse.x, mouse.y)
            if (space.g.dockBelow)
                space.g.bottomSize = Math.round(Math.max(165, Math.min(space.g.bottomLimit, startSize + origin.y - p.y)))
            else
                space.g.rightSize = Math.round(Math.max(320, Math.min(space.g.rightLimit, startSize + origin.x - p.x)))
        }
        onDoubleClicked: if (space.g.dockBelow) space.g.bottomSize = 246; else space.g.rightSize = 360
        Rectangle {
            width: space.g.dockBelow ? parent.width : 2
            height: space.g.dockBelow ? 2 : parent.height
            color: resize.pressed || resize.containsMouse ? Theme.accent : Theme.stroke
        }
    }
    StudioStatus {
        width: parent.width; height: space.g.statusHeight
        anchors.bottom: parent.bottom
        visible: height > 0
        player: space.player
        onDiagnostics: space.diagnosticsRequested()
    }
}

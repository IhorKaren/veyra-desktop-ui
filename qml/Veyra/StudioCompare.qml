import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

StudioButton {
    id: trigger
    required property var player
    objectName: "studio-ab"
    text: "A/B"
    readonly property bool busy: player.openingSource === true || player.captureEnhancementLoading === true
                                 || player.nrPreparing === true
    hint: busy ? "Preparing picture…" : "Compare picture presets"
    readonly property var session: player.studioState || ({})
    selected: panel.opened || session.active === 1
    onClicked: panel.visible ? panel.close() : panel.open()
    onVisibleChanged: if (!visible) panel.close()

    Popup {
        id: panel
        property int picking: -1
        property bool rejected: false
        // Chain, Color, FrameGeneration and Flow. No audio-only or Node entries.
        readonly property int pictureMask: 1 | 2 | 4 | 16
        readonly property var choices: (trigger.player.presets || []).filter(p => !p.nodeMode && (p.contents & pictureMask))
        function select(side, entry) {
            rejected = !trigger.player.studioSelect(side, entry ? entry.index : -1, entry ? entry.name : "")
            if (!rejected) picking = -1
        }
        // Position relative to the live button. Mapping to the overlay before
        // the first layout pass can cache a position outside the window.
        parent: trigger
        x: trigger.width - width
        y: trigger.height + 4
        margins: 4
        width: Math.min(390, trigger.Window.width - 8)
        padding: 6
        focus: true
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
        onClosed: { picking = -1; rejected = false }
        background: Rectangle { radius: 5; color: Theme.popover; border.color: Theme.stroke2 }
        contentItem: ColumnLayout {
            objectName: "videoCover"
            spacing: 4
            component Slot: RowLayout {
                required property int side
                readonly property string label: side ? trigger.session.b || "" : trigger.session.a || "Current"
                readonly property bool active: (trigger.session.active || 0) === side
                id: slot
                spacing: 1
                Layout.fillWidth: true
                StudioButton {
                    objectName: "studio-compare-" + slot.side
                    text: slot.side ? "B" : "A"
                    hint: "Show " + text
                    selected: slot.active
                    onClicked: {
                        if (slot.label) panel.select(slot.side, null)
                        else panel.picking = slot.side
                    }
                }
                StudioButton {
                    objectName: "studio-pick-" + slot.side
                    text: (slot.label || "Choose preset") + "  ▾"
                    hint: slot.label
                    Layout.fillWidth: true
                    Layout.preferredWidth: 132
                    Layout.minimumWidth: 0
                    selected: panel.picking === slot.side || slot.active
                    onClicked: panel.picking = panel.picking === slot.side ? -1 : slot.side
                }
            }
            RowLayout {
                Layout.fillWidth: true
                enabled: !trigger.busy
                spacing: 3
                Slot { side: 0 }
                StudioButton {
                    objectName: "studio-swap"
                    glyph: "refresh"
                    hint: "Switch between A and B"
                    enabled: !!trigger.session.b
                    onClicked: panel.select(trigger.session.active ? 0 : 1, null)
                }
                Slot { side: 1 }
            }
            Text {
                visible: trigger.busy || panel.rejected || (panel.picking >= 0 && !panel.choices.length)
                text: trigger.busy ? "Preparing picture…" : panel.rejected ? "Couldn't apply preset. Check the chain and try again." : "No picture presets in List mode."
                font.pixelSize: 11; color: Theme.t2
                Layout.fillWidth: true; wrapMode: Text.Wrap
            }
            ListView {
                visible: panel.picking >= 0
                Layout.fillWidth: true
                enabled: !trigger.busy
                Layout.preferredHeight: Math.min(contentHeight, 210, Math.max(28, trigger.Window.height - 110))
                clip: true
                model: panel.choices
                delegate: StudioButton {
                    required property var modelData
                    objectName: "studio-choice-" + modelData.index
                    width: ListView.view.width - 8
                    text: modelData.name
                    hint: text
                    leading: true
                    onClicked: panel.select(panel.picking, modelData)
                }
                ScrollBar.vertical: ScrollBar {}
            }
        }
    }
}

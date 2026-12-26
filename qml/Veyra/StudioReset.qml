import QtQuick
import QtQuick.Controls

AbstractButton {
    id: reset
    required property var slider
    required property bool labelHovered
    objectName: "studio-reset-" + (slider?.objectName || "")
    visible: !!slider?.inlineReset
    enabled: visible && slider.enabled && slider.enabledControl && !slider.dragging
             && Math.abs(slider.value - slider.resetAmount) > .000001
    opacity: enabled && (labelHovered || hovered || visualFocus) ? 1 : 0
    hoverEnabled: true
    implicitWidth: 17; implicitHeight: 17
    focusPolicy: Qt.StrongFocus
    background: null
    padding: 0
    text: {
        if (!visible) return ""
        const n = Number((slider.resetAmount * slider.inputScale).toFixed(4))
        return "Reset to " + n + (slider.inputScale === 100 ? "%" : "")
               + " · " + (slider.hasPreset ? slider.reference.name || "Preset" : "Default")
    }
    Accessible.name: text
    contentItem: Item {
        VIcon {
            anchors.centerIn: parent
            name: "reset"; size: 12
            color: reset.hovered || reset.visualFocus ? Theme.accent : Theme.t2
        }
    }
    ToolTip {
        visible: reset.enabled && (reset.hovered || reset.visualFocus)
        delay: 350
        padding: 3; leftPadding: 5; rightPadding: 5
        contentItem: Text {
            text: reset.text
            textFormat: Text.PlainText
            color: Theme.t1
            font.family: Theme.fontUi; font.pixelSize: 10
            elide: Text.ElideRight
        }
        background: Rectangle { radius: 3; color: Theme.popover; border.color: Theme.stroke2 }
    }
    onClicked: slider.restoreValue()
}

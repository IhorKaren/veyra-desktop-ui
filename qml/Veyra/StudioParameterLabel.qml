import QtQuick
import QtQuick.Controls

// Reserve space before hover so that neither the label nor its rail jumps.
// Most rows have no reset target. Keep the button and tooltip out of those rows.
Text {
    id: label
    required property var slider
    property string help: ""
    Accessible.description: help
    rightPadding: reset.active ? 20 : 0
    HoverHandler { id: hover; enabled: reset.active || label.help.length > 0 }
    StudioHint {
        hovered: hover.hovered && !reset.item?.hovered
        message: label.help
    }
    Loader {
        id: reset
        active: !!label.slider?.inlineReset
        anchors.verticalCenter: parent.verticalCenter
        x: Math.max(0, Math.min(label.contentWidth + 3, label.width - width))
        sourceComponent: StudioReset {
            slider: label.slider
            labelHovered: hover.hovered
        }
    }
}

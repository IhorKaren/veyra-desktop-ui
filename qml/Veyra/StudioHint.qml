import QtQuick
import QtQuick.Controls.Basic as Basic

// Instantiate the popup only for the control under the pointer.
Loader {
    id: hint
    required property string message
    required property bool hovered
    active: Theme.studio && hovered && message.length > 0
    sourceComponent: Basic.ToolTip {
        parent: hint.parent
        visible: true
        delay: 400
        padding: 5
        width: Math.min(290, implicitWidth)
        contentItem: Text {
            text: hint.message
            textFormat: Text.PlainText
            font.family: Theme.fontUi
            font.pixelSize: 11
            color: Theme.t1
            wrapMode: Text.Wrap
        }
        background: Rectangle { radius: 3; color: Theme.popover; border.color: Theme.stroke2 }
    }
}

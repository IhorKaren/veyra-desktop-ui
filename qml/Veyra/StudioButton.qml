import QtQuick
import QtQuick.Controls

AbstractButton {
    id: button
    property string glyph: ""
    property string hint: ""
    property bool selected: false
    property bool leading: false
    property bool underline: false
    property color ink: selected ? Theme.accent : hovered || visualFocus ? Theme.t1 : Theme.t2
    implicitWidth: text ? caption.implicitWidth + (glyph ? 36 : 16) : 26
    implicitHeight: 26
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true
    opacity: enabled ? 1 : .45
    Accessible.name: text || hint
    ToolTip.visible: hovered && !!hint && (hint !== text || caption.truncated)
    ToolTip.text: hint
    ToolTip.delay: 450
    background: Rectangle {
        color: button.down || button.hovered ? Theme.tint(.09)
             : button.selected && !button.underline ? Theme.accentSoft : "transparent"
        radius: 3
        border.width: button.visualFocus ? 1 : 0
        border.color: Theme.accent
        Rectangle {
            visible: button.selected && (button.underline || button.leading)
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            width: button.underline ? parent.width : 2
            height: button.underline ? 2 : parent.height
            color: Theme.accent
        }
    }
    contentItem: Item {
        VIcon {
            visible: !!button.glyph
            name: button.glyph
            size: 14
            color: button.ink
            anchors.verticalCenter: parent.verticalCenter
            x: button.text ? 7 : (parent.width-width)/2
        }
        Text {
            id: caption
            text: button.text
            textFormat: Text.PlainText
            anchors.fill: parent
            anchors.leftMargin: button.glyph ? 27 : 6
            anchors.rightMargin: 6
            font.family: Theme.fontUi
            font.pixelSize: 12
            color: button.ink
            horizontalAlignment: button.leading ? Text.AlignLeft : Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
    }
}

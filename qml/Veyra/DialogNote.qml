// Shared dialog presentation; extracted without changing geometry or motion.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    property string text: ""
    Layout.fillWidth: true
    Layout.topMargin: 8
    readonly property int inset: Theme.studio ? 6 : 9
    implicitHeight: noteText.implicitHeight + 2 * inset
    radius: Theme.studio ? Theme.rCtl : 9
    color: Theme.studio ? Theme.controlFill : Qt.rgba(0.961, 0.784, 0.294, 0.06)
    Rectangle { visible: Theme.studio; width: 2; height: parent.height; color: Theme.accent }
    Text {
        id: noteText
        anchors.fill: parent
        anchors.margins: parent.inset
        text: parent.text
        color: Theme.t2
        font.family: Theme.fontUi
        font.pixelSize: Theme.fsSmall
        wrapMode: Text.WordWrap
    }
}

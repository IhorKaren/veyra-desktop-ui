import QtQuick
import QtQuick.Controls

Rectangle {
    id: banner
    // The native video host subtracts visible videoCover items from its region.
    objectName: "videoCover"
    property real coverRadius: radius
    property string version: ""
    property bool shown: false
    signal openRequested()
    width: Theme.studio && parent ? Math.min(440, parent.width - 20) : 500
    height: Theme.studio ? Math.max(36, message.implicitHeight + 14) : Math.max(54, message.implicitHeight + 24)
    radius: Theme.studio ? Theme.rCard : 10
    color: Theme.studio ? Theme.popover : "#17251E"
    border.color: Theme.studio ? Theme.accent : "#426C51"
    visible: shown
    function show(value) { version = value; shown = true; dismissTimer.restart() }
    function dismiss() { shown = false; dismissTimer.stop() }
    // One-shot only: idle UI and playback render rates are unchanged.
    Timer { id: dismissTimer; interval: 8000; onTriggered: banner.shown = false }
    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: { banner.openRequested(); banner.dismiss() }
    }
    Text {
        id: message
        anchors.left: parent.left
        anchors.leftMargin: 16
        anchors.right: closeButton.left
        anchors.rightMargin: 8
        anchors.verticalCenter: parent.verticalCenter
        text: Theme.studio && typeof veyra !== "undefined" && veyra.updates.portable.ready
              ? "Studio " + banner.version + " is ready. Click for restart options."
              : qsTr("发现新版本 %1，点击查看更新").arg(banner.version)
        color: Theme.studio ? Theme.t1 : "#D5F3DE"
        font.family: Theme.fontUi
        font.pixelSize: Theme.fsBody
        wrapMode: Text.WordWrap
        textFormat: Text.PlainText
    }
    VButton {
        id: closeButton
        objectName: "update-dismiss"
        anchors.right: parent.right
        anchors.rightMargin: 8
        anchors.verticalCenter: parent.verticalCenter
        icon: true
        iconName: "x"
        ghost: true
        tip: qsTr("关闭")
        onClicked: banner.dismiss()
    }
}

"""Run twice with PySide6 6.8, with and without --studio-ui. No player or hardware."""
import os
from pathlib import Path
import sys

os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software",
                  QT_QUICK_CONTROLS_STYLE="Basic", QML_DISABLE_DISK_CACHE="1")
from PySide6.QtCore import QObject, QPoint, QUrl, Qt, QCoreApplication, QEvent
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtTest import QTest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = b"""
import QtQuick
import Veyra 1.0
Window {
    id: w
    visible: true
    width: 960
    height: 240
    property bool studio: Theme.studio
    property int canvasZoomEvents: 0
    WheelHandler { target: null; onWheel: event => w.canvasZoomEvents++ }
    property bool isMax: false
    property string action: ""
    property real volume: 0.24
    property real intensity: 0.9
    property var baseline: 0.85
    property int resets: 0
    property bool toggled: false
    property alias mode: mock.nodeMode
    property alias currentNames: bar.names
    property alias allowed: slider.enabledControl
    property alias grid: slider.stepSize
    property alias typing: number.editing
    property alias switchSize: sw.width
    property alias menuVisible: quality.menuVisible
    VSelect {
        id: quality
        objectName: "quality"
        x: 700; y: 65
        value: "High"
        options: [{id:"high",label:"High"}, {id:"low",label:"Low"}]
        onPicked: id => w.action = "quality:" + id
    }
    QtObject {
        id: mock
        property int nodeMode: 0
        property string sourceName: "Synthetic test source"
        property string currentPresetName: "List"
        property var presets: [{name:"List",index:0,nodeMode:false},{name:"Graph",index:9,nodeMode:true}]
        property var scenarioPresets: [{id:"game",label:"Games"}]
        property var moonlight: null
        property var xbox: null
        function openFileDialog() { w.action = "file" }
        function applyPresetIndex(i) { w.action = "preset:" + i }
        function applyScenarioPreset(i) { w.action = "scenario:" + i }
    }
    StudioTitleBar {
        id: bar
        visible: w.studio
        width: parent.width
        height: 34
        player: mock
        currentPage: "pro"
        maximized: w.isMax
        readonly property string names: presetCommands().map(p => p.label).join("|")
        onRequestPage: p => w.action = p
        onRequestMinimize: w.action = "min"
        onRequestMaximize: { w.action = "max"; w.isMax = !w.isMax }
        onRequestClose: w.action = "close"
        onRequestSection: key => w.action = key
    }
    VSlider {
        id: slider
        objectName: "rail"
        x: 40; y: 70; width: 200
        from: 0; to: 2; inputScale: 100
        value: w.volume
        onMoved: v => w.volume = v
    }
    VSliderValue {
        id: number
        objectName: "number"
        x: 250; y: 70; width: 50
        slider: slider
        text: Math.round(w.volume * 100) + "%"
    }
    VRow {
        x: 80; y: 145; width: 370
        label: "Intensity"
        value: w.intensity.toFixed(2)
        VSlider {
            objectName: "intensity"
            value: w.intensity
            resettable: true; defaultValue: -1
            presetValue: w.baseline
            onMoved: amount => { w.intensity = amount; w.resets++ }
        }
    }
    VSwitch {
        id: sw
        objectName: "switch"
        x: 40; y: 120
        checked: w.toggled
        onToggled: b => w.toggled = b
    }
}
"""


def run():
    app = QGuiApplication(sys.argv)
    studio = "--studio-ui" in app.arguments()
    engine = QQmlEngine()
    warnings = []
    engine.warnings.connect(lambda errors: warnings.extend(e.toString() for e in errors))
    engine.addImportPath(str(ROOT / "qml"))
    engine.rootContext().setContextProperty("vySoftwareUi", True)
    shell = QQmlComponent(engine)
    shell.loadFromModule("Veyra", "Main")
    assert shell.isReady(), shell.errorString()
    # Also cover files opened by a URL or a conditional Loader. Theme is
    # a module singleton and is exercised by the fixture.
    compiled = 0
    for path in sorted((ROOT / "qml/Veyra").rglob("*.qml")):
        if path.name == "Theme.qml":
            continue
        unit = QQmlComponent(engine, QUrl.fromLocalFile(str(path)))
        assert unit.isReady(), (path, unit.errorString())
        compiled += 1
    component = QQmlComponent(engine)
    component.setData(FIXTURE, QUrl.fromLocalFile(str(Path(__file__).with_suffix(".qml"))))
    assert component.isReady(), component.errorString()
    win = component.create()
    assert isinstance(win, QQuickWindow), component.errorString()
    QTest.qWait(80)
    assert win.property("studio") == studio

    def items(parent):
        for item in parent.childItems():
            yield item
            yield from items(item)

    def point(name):
        item = next(i for i in items(win.contentItem()) if i.objectName() == name and i.isVisible())
        return item.mapToScene(item.boundingRect().center()).toPoint()

    def click(name):
        QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, point(name))
        QTest.qWait(15)

    def choose(menu, down, expected):
        popup = win.findChild(QObject, "studio-menu")
        win.setProperty("action", "")
        click("studio-" + menu)
        QTest.qWait(180)
        assert popup.property("visible"), menu
        assert popup.property("y") >= 34, menu
        for _ in range(down):
            QTest.keyClick(win, Qt.Key_Down)
        QTest.keyClick(win, Qt.Key_Return)
        for _ in range(60):
            QTest.qWait(20)
            if not popup.property("visible"):
                break
        assert not popup.property("visible"), menu
        assert win.property("action") == expected, (menu, win.property("action"), expected)

    def wheel(name, delta, expected):
        QTest.wheelEvent(win, point(name), QPoint(0, delta))
        QTest.qWait(10)
        assert abs(win.property("volume") - expected) < 1e-6, (name, win.property("volume"), expected)

    assert win.property("switchSize") == (22 if studio else 34)
    for close in ("trigger", "outside", "escape", "pick"):
        click("quality")
        QTest.qWait(240)
        assert win.property("menuVisible"), close
        if close == "trigger":
            click("quality")
        elif close == "outside":
            QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, QPoint(620, 200))
        elif close == "escape":
            QTest.keyClick(win, Qt.Key_Escape)
        else:
            QTest.keyClick(win, Qt.Key_Down)
            QTest.keyClick(win, Qt.Key_Down)
            QTest.keyClick(win, Qt.Key_Return)
        for _ in range(48):
            QTest.qWait(20)
            if not win.property("menuVisible"):
                break
        assert not win.property("menuVisible"), close
        assert win.property("action") == ("quality:low" if close == "pick" else ""), close
    win.setProperty("action", "")
    assert any(i.isVisible() and i.objectName() == "studio-titlebar" for i in items(win.contentItem())) == studio
    click("switch")
    assert win.property("toggled")
    wheel("rail", 60, .24)
    wheel("rail", 60, .25 if studio else .24)
    wheel("number", -120, .24)
    # The node canvas also has a wheel handler. Only one of the two may run.
    assert win.property("canvasZoomEvents") == (0 if studio else 3)
    win.setProperty("volume", 1.99)
    wheel("rail", 240, 2 if studio else 1.99)
    win.setProperty("volume", .20)
    win.setProperty("allowed", False)
    wheel("number", 120, .20)
    wheel("rail", -120, .20)
    win.setProperty("allowed", True)
    win.setProperty("grid", .05)
    wheel("rail", 120, .25 if studio else .20)
    win.setProperty("grid", 0)
    click("number")
    assert win.property("typing")
    wheel("rail", 120, .25 if studio else .20)
    QTest.keyClick(win, Qt.Key_3)
    QTest.keyClick(win, Qt.Key_8)
    QTest.keyClick(win, Qt.Key_Return)
    assert not win.property("typing") and abs(win.property("volume") - .38) < 1e-6
    wheel("rail", 120, .39 if studio else .38)
    win.setProperty("volume", .01)
    wheel("number", -240, 0 if studio else .01)
    click("rail")
    assert abs(win.property("volume") - 1) < 1e-6
    if studio:
        reset = next(i for i in items(win.contentItem()) if i.objectName() == "studio-reset-intensity")
        assert reset.opacity() == 0
        QTest.mouseMove(win, point("studio-reset-intensity") - QPoint(21, 0))
        QTest.qWait(50)
        assert reset.opacity() == 1
        click("studio-reset-intensity")
        assert win.property("intensity") == .85 and win.property("resets") == 1
        assert win.property("volume") == 1
        win.setProperty("baseline", None)
        click("studio-reset-intensity")
        assert win.property("intensity") == -1 and win.property("resets") == 2
        for width in [960, 720, 440]:
            win.resize(width, 240)
            QTest.qWait(30)
            assert width - 30 < point("studio-window-close").x() < width
            assert point("studio-help").x() < point("studio-window-min").x()
        win.resize(960, 240)
        QTest.qWait(30)
        for action in ["min", "max", "close"]:
            click("studio-window-" + action)
            assert win.property("action") == action
        assert win.property("isMax")
        QTest.mouseDClick(win, Qt.LeftButton, Qt.NoModifier, point("studio-drag"))
        QTest.qWait(40)
        assert not win.property("isMax")
        choose("file", 1, "file")
        choose("view", 3, "min")
        choose("help", 2, "keys")
        assert win.property("currentNames").startswith("Games|List|")
        choose("presets", 1, "scenario:game")
        choose("presets", 2, "preset:0")
        win.setProperty("mode", 1)
        assert win.property("currentNames").startswith("Graph|")
        choose("presets", 1, "preset:9")
    win.close()
    win.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert not warnings, warnings
    print("PASS", "Studio" if studio else "Default", compiled, "QML components loaded and offscreen input checks")


if __name__ == "__main__":
    run()

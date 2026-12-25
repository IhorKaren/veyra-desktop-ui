"""Offscreen integration checks for the real ProPage with a synthetic player.

Run with PySide6 Essentials 6.8.3. No player binary, device or user data is opened.
"""
import json
import os
from pathlib import Path
import re
import sys

os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software",
                  QT_QUICK_CONTROLS_STYLE="Basic", QML_DISABLE_DISK_CACHE="1")
from PySide6.QtCore import QCoreApplication, QEvent, QObject, QPoint, Qt, QTranslator, QUrl
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtTest import QTest

ROOT = Path(__file__).resolve().parents[2]


class English(QTranslator):
    catalog = {e["zh"]: e["en"] for e in json.loads(
        (ROOT / "i18n/catalog.json").read_text("utf-8-sig"))["entries"] if e.get("en")}

    def translate(self, context, text, *args):
        return self.catalog.get(text, text)

    def isEmpty(self):
        return False


def fake_player(editor_data=False):
    # Keep default values for the many inactive editor branches in sync with
    # their Qt types. Only the explicit fixture actions below have side effects.
    header = (ROOT / "include/veyra/ui/QmlPlayerBridge.h").read_text("utf8")
    defaults = {"QVariantMap": {}, "QVariantList": [], "QStringList": [], "QString": "",
                "bool": False, "QColor": "#ff6600"}
    fields = re.findall(r"Q_PROPERTY\(([\w*]+)\s+(\w+)\s+READ", header)
    props = {k: defaults.get(t, None if "*" in t else 0) for t, k in fields}
    props.update(
        liveTimeshift={"available": False},
        colourState={"enabled": True, "calibrationHue": [0]*3, "calibrationSaturation": [0]*3},
        hdrRecommendation={"available": False}, hdrDisplayInfo={"valid": False},
        hdrDials={"shadowLift": 0, "brightness": 0, "highlight": 0},
        hasSource=True, isCapture=True, sourceName="HDMI / Capture",
        captureDeviceLabel="AVerMedia GC553G2", sourceKind="capture",
        paused=False, running=True, volume=.24, maximumVolume=2,
        submitFpsKnown=True, submitFps=59.9, outputRateRatio=.999,
        stageBudgetMs=33.33, chainTotalMsKnown=True, chainTotalMs=18.4,
        gpuUtilizationKnown=True, gpuUtilization=78, statusText="Connected",
        sourceSummary="2560 × 1440", currentPresetName="Quality Optimized",
        studioState=dict(active=0, a="Quality Optimized", b="", reference={
            "name": "Quality Optimized", "nr": [{"index": 7, "intensity": .55}, {"index": 5, "intensity": .85}]}),
        presets=[dict(name="Quality Optimized", index=0, nodeMode=False, contents=31),
                 dict(name="Quality · No NR", index=8, nodeMode=False, contents=1),
                 dict(name="Graph", index=12, nodeMode=True, contents=31)],
        chain=[dict(index=i, id=i+1, label=x, type=t, enabled=True)
               for i, (x, t) in enumerate([("Color", "color"), ("RTX SR", "sr"),
                                          ("VFG ×2", "frame-generation")])],
        lastAction="", preferences={"introAnimation": False}, reducedMotion=True)
    methods = {}
    for kind, name in re.findall(r"Q_INVOKABLE\s+(\w+)\s+(\w+)\(", header):
        if name not in props:
            methods[name] = "return (" + json.dumps(defaults.get(kind, 0)) + ")"
    methods.update(
        takeScreenshot='lastAction="screenshot"',
        setPreference="""const [key, value] = arguments
            const copy = Object.assign({}, preferences)
            copy[key] = value
            preferences = copy
            lastAction = key + '/' + value
            return true""",
        studioSelect="""const [side, index, name] = arguments
            if (index >= 0 && !presets.some(p=>p.index === index && p.name === name)) return false
            const s = Object.assign({}, studioState, {active: side})
            if (index >= 0) s[side ? 'b' : 'a'] = name
            s.reference = {name: side ? s.b : s.a}
            studioState = s
            lastAction = 'compare' + side + '/' + index
            return true""",
        effectAvailability="return ({available:true})",
        openCaptureDialog='lastAction="capture"', openFileDialog='lastAction="file"',
        applyPresetIndex='lastAction="apply"+arguments[0]', togglePlayPause="paused=!paused",
        toggleCompare="compareMode = compareMode ? 0 : 1")
    if editor_data:
        from studio_editor_cases import populate
        populate(props, methods)
    return "\n".join(["import QtQuick", "QtObject {", "signal settingsChanged()", "signal snapshotChanged()"]
                     + ["signal nrLabPreviewChanged()", "signal colourParamsChanged()"]
                     + [f"property var {k}: ({json.dumps(v)})" for k, v in props.items()]
                     + [f"function {k}(){{{v}}}" for k, v in methods.items()] + ["}"])


HARNESS = """import QtQuick
import Veyra 1.0
import "."
Window {
    id: win
    visible: true
    width: 1100; height: 700
    property string shownPage: "pro"
    property string leavingPage: ""
    property bool fullscreen: false
    property bool maximized: false
    property string action: ""
    property bool showColors: false
    property bool testLayers: false
    property real intensity: 0.24
    property int layerIndex: 5
    property string lastEdit: ""
    property string testPalette: "classic"
    Binding { target: Theme; property: "studioPrefs"; value: veyra.preferences }
    Binding { target: Theme; property: "paletteName"; value: win.testPalette }
    Binding { target: Theme; property: "accentName"; value: veyra.preferences.studioAccent || "mint" }
    readonly property color ink: Theme.accent
    readonly property color surface: Theme.studioSurface
    readonly property color matte: Theme.studioPreview
    Item {
        anchors.fill: parent
        id: homeArea
        ProPage {
            id: pro
            objectName: "probe"
            home: homeArea; pageId: "pro"
            topChromeInset: Theme.studio ? 34 : 0
            onRequestPage: p=>win.action=p
            onRequestDialog: k=>win.action=k
            onRequestFullscreen: win.action="fullscreen"
            onRequestDiagnostics: win.action="diag"
        }
    }
    StudioTitleBar {
        visible: Theme.studio
        width: parent.width; height: 34; player: veyra; currentPage: "pro"
        originalControls: pro.originalControls
        proController: pro
        onRequestWorkspace: command => {
            if(command==="restore") pro.restoreWorkspace()
            else pro.originalControls=!pro.originalControls
        }
    }
    StudioAppearance {
        visible: win.showColors
        x: 16; y: 80; width: 520
        player: veyra
    }
    Loader {
        active: win.testLayers
        x: 10; y: 40; width: 640
        sourceComponent: NrLayerEditor {
            layerData: ({index:win.layerIndex, enabled:true, runtime:2, sizePolicy:1, intensity:win.intensity,
                         skin:1, tone:1, style:1, structure:1, autoMask:false, uiCorrection:false, temporal:false,
                         total:1, brighten:1, darken:1, color:1, luminance:1})
            onEdited: (idx,k,v) => { win.lastEdit=idx+"/"+k; win.intensity=v }
        }
    }
}"""


def run():
    original = "--original" in sys.argv
    app = QGuiApplication([sys.argv[0]] if original else [sys.argv[0], "--studio-ui"])
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for filename in ["segoeui.ttf", "seguisb.ttf", "consola.ttf", "msyh.ttc"]:
        if (fonts / filename).is_file():
            QFontDatabase.addApplicationFont(str(fonts / filename))
    QFont.insertSubstitution("Noto Sans SC", "Segoe UI")
    translator = English()
    app.installTranslator(translator)
    engine = QQmlEngine()
    engine.addImportPath(str(ROOT / "qml"))
    warnings = []
    engine.warnings.connect(lambda errs: warnings.extend(e.toString() for e in errs))
    components = []

    def create(source):
        c = QQmlComponent(engine)
        c.setData(source.encode(), QUrl.fromLocalFile(str(ROOT / "qml/Veyra/StudioHarness.qml")))
        components.append(c)
        assert c.isReady(), c.errorString()
        instance = c.create()
        assert instance, c.errorString()
        return instance

    editor_data = "--editors" in sys.argv
    player = create(fake_player(editor_data))
    engine.rootContext().setContextProperty("veyra", player)
    engine.rootContext().setContextProperty("vySoftwareUi", True)
    win = create(HARNESS)
    assert isinstance(win, QQuickWindow)
    QTest.qWait(250)

    def items(parent):
        for item in parent.childItems():
            yield item
            yield from items(item)

    def find(name):
        return next(i for i in items(win.contentItem()) if i.objectName() == name)

    def point(name):
        item = find(name)
        assert item.isVisible(), name
        return item.mapToScene(item.boundingRect().center()).toPoint()

    def click(name):
        QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, point("studio-" + name))
        QTest.qWait(35)

    pro = find("probe")
    layout = pro.findChild(QObject, "studio-layout")
    if original:
        assert not pro.property("studio")
        for tab in ["audio", "color", "fg", "display", "quality"]:
            pro.setProperty("tab", tab)
            QTest.qWait(35)
            area = find("videoArea")
            viewport = pro.property("videoViewport")
            assert area.mapToScene(area.boundingRect().topLeft()) == viewport.topLeft()
            assert area.size() == viewport.size()
        win.close()
        win.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        assert not warnings, warnings[:5]
        print("PASS original ProPage geometry in five tabs")
        return

    def check_geometry():
        v = pro.property("videoViewport")
        area = find("videoArea")
        assert area.mapToScene(area.boundingRect().topLeft()) == v.topLeft(), v
        assert area.size() == v.size(), (area.size(), v)
        assert v.height() > 0 and v.width() > 0 and v.y() == 34
        assert v.bottom() <= win.height() and v.right() <= win.width()
        for name in ["studio-sidebar", "studio-transport", "studio-chain", "pro-inspector",
                     "studio-dock-header", "studio-dock-footer"]:
            panel = find(name)
            if panel.isVisible():
                rect = panel.mapRectToScene(panel.boundingRect())
                assert not v.intersects(rect), (name, rect, v)
                assert rect.bottom() <= win.height() and rect.right() <= win.width()
        return v

    first = check_geometry()
    if editor_data:
        from studio_editor_cases import check_editors, check_windows
        check_editors(win, player, layout, click, point, find, check_geometry)
        win.close()
        win.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        check_windows(engine, create, player, items)
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        assert not warnings, warnings[:5]
        print("PASS Studio editors")
        return
    win.setProperty("testLayers", True)
    QTest.qWait(120)
    for index, expected in [(5, .85), (7, .55), (3, 1)]:
        win.setProperty("layerIndex", index)
        QTest.qWait(35)
        reset = find("studio-reset-nr-intensity")
        assert ("Default" if index == 3 else "Quality Optimized") in reset.property("text")
        click("reset-nr-intensity")
        assert win.property("lastEdit") == f"{index}/intensity"
        assert abs(win.property("intensity") - expected) < .000001
    win.setProperty("testLayers", False)
    win.setProperty("showColors", True)
    QTest.qWait(70)
    click("studioPanelDark-#182638")
    assert win.property("surface").name() == "#182638"
    click("studioPreview-#333e4d")
    assert win.property("matte").name() == "#333e4d"
    click("studioAccent-#b495ff")
    assert win.property("ink").name() == "#b495ff"
    win.setProperty("testPalette", "light")
    QTest.qWait(50)
    assert win.property("surface").name() == "#f5f6f8"
    assert win.property("ink").name() != "#b495ff"
    click("hex-studioPreview")
    QTest.keyClick(win, Qt.Key_A, Qt.ControlModifier)
    for key in [Qt.Key_NumberSign] + [Qt.Key_A] * 6:
        QTest.keyClick(win, key)
    QTest.keyClick(win, Qt.Key_Return)
    assert win.property("matte").name() == "#aaaaaa"
    win.setProperty("testPalette", "classic")
    win.setProperty("showColors", False)
    assert win.property("surface").name() == "#182638"
    for action in ["screenshot", "start", "cancel"]:
        click("tools")
        QTest.qWait(100)
        QTest.keyClick(win, Qt.Key_Down)
        if action != "screenshot":
            QTest.keyClick(win, Qt.Key_Down)
        QTest.keyClick(win, Qt.Key_Return)
        QTest.qWait(130)
        assert player.property("lastAction") == "screenshot"
        assert pro.property("studioCountdown") == (3 if action == "start" else 0)
    # Engine normalization can remove the exact settings match.
    player.setProperty("currentPresetName", "Custom")
    assert find("studio-preset-0").property("selected")
    assert find("studio-title-preset").property("text") == "Quality Optimized"
    player.setProperty("applying", True)
    QTest.qWait(200)
    assert find("studio-applying").isVisible()
    assert point("studio-applying").y() < 34
    player.setProperty("applying", False)
    assert not find("studio-applying").isVisible()
    click("ab")
    assert 34 <= point("studio-swap").y() < 100
    assert win.width() - 450 < point("studio-swap").x() < win.width()
    click("ab")
    QTest.qWait(120)
    assert not any(i.isVisible() and i.objectName() == "studio-swap" for i in items(win.contentItem()))
    click("ab")
    click("pick-1")
    assert not any(i.objectName() == "studio-choice-12" for i in items(win.contentItem()))
    click("choice-8")
    assert player.property("lastAction") == "compare1/8"
    assert find("studio-preset-8").property("selected")
    assert not find("studio-preset-0").property("selected")
    assert find("studio-title-preset").property("text") == "Quality · No NR"
    click("swap")
    assert player.property("lastAction") == "compare0/-1"
    assert find("studio-preset-0").property("selected")
    click("compare-1")
    assert player.property("lastAction") == "compare1/-1"
    QTest.keyClick(win, Qt.Key_Escape)
    QTest.qWait(120)
    assert check_geometry() == first
    click("reset-all")
    QTest.qWait(180)
    assert find("pro-destroy-confirm").property("shown")
    QTest.keyClick(win, Qt.Key_Escape)
    QTest.qWait(230)
    assert not find("pro-destroy-confirm").property("shown")
    click("capture")
    assert player.property("lastAction") == "capture"
    click("open")
    assert player.property("lastAction") == "file"
    for index in [8, 0]:
        click(f"preset-{index}")
        assert player.property("lastAction") == f"apply{index}"
    assert find("studio-presets-list").property("count") == 2
    for button, expected in [("save-as", "save"), ("manage", "manage"), ("settings", "set"),
                             ("fullscreen", "fullscreen"), ("diagnostics", "diag")]:
        click(button)
        assert win.property("action") == expected
    for name in ["studio-volume", "studio-volume-value"]:
        QTest.wheelEvent(win, point(name), QPoint(0, 120))
        QTest.qWait(10)
    assert abs(player.property("volume") - .26) < .0001
    click("mute")
    assert player.property("muted")
    click("pause")
    assert player.property("paused")
    click("compare-original")
    assert player.property("compareMode") == 1
    meter = find("studio-gpu")
    assert abs(meter.property("ratio") - .78) < .0001
    tone = meter.property("tone")
    player.setProperty("gpuUtilization", 100)
    assert meter.property("tone") != tone
    player.setProperty("gpuUtilizationKnown", False)
    assert meter.property("ratio") < 0 and "—" in meter.property("label")
    click("collapse")
    assert check_geometry().x() == 40
    click("toggle-sidebar")
    assert check_geometry() == first
    click("toggle-sidebar")
    click("hide-chain")
    click("hide-panel")
    expanded = check_geometry()
    assert expanded.width() == win.width() and expanded.height() > first.height()
    click("toggle-panel")
    click("dock-bottom")
    assert layout.property("dockBelow")
    click("toggle-chain")
    click("toggle-panel")
    click("node-0")
    assert pro.property("tab") == "color" and layout.property("dockOpen")
    for tab in ["audio", "display", "fg", "quality"]:
        click("tab-" + tab)
        assert pro.property("tab") == tab
        check_geometry()
    click("dock-right")
    assert not layout.property("dockBelow")
    start = point("studio-resize")
    end = start - QPoint(40, 0)
    before = check_geometry()
    QTest.mousePress(win, Qt.LeftButton, Qt.NoModifier, start)
    QTest.mouseMove(win, end)
    QTest.mouseRelease(win, Qt.LeftButton, Qt.NoModifier, end)
    QTest.qWait(40)
    assert check_geometry().width() == before.width() - 40
    for down in [7, 6]:
        click("view")
        QTest.qWait(120)
        for _ in range(down):
            QTest.keyClick(win, Qt.Key_Down)
        QTest.keyClick(win, Qt.Key_Return)
        QTest.qWait(200)
        assert pro.property("originalControls") == (down == 7)
    assert check_geometry() == first

    count = 0
    for width, height in [(720, 260), (720, 440), (990, 680), (1440, 900), (440, 700)]:
        win.resize(width, height)
        QTest.qWait(30)
        click("ab")
        click("pick-0")
        for name in ("studio-compare-0", "studio-pick-1", "studio-choice-8"):
            option = find(name)
            assert option.isVisible() and win.contentItem().boundingRect().contains(
                option.mapRectToScene(option.boundingRect())), (width, name)
        QTest.keyClick(win, Qt.Key_Escape)
        QTest.qWait(95)
        for timeline in [False, True]:
            player.setProperty("timelineSeekable", timeline)
            for sidebar in [0, 1, 2]:
                layout.setProperty("sidebar", sidebar)
                for bottom in [False, True]:
                    layout.setProperty("bottom", bottom)
                    for panel in [True, False]:
                        layout.setProperty("panel", panel)
                        for chain in [False, True]:
                            layout.setProperty("chain", chain)
                            QCoreApplication.processEvents()
                            check_geometry()
                            count += 1
    win.close()
    win.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert not warnings, warnings[:5]
    print("PASS Studio ProPage actions and", count, "layout combinations")


if __name__ == "__main__":
    run()

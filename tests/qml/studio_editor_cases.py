"""Additional fixtures for test_studio_workspace.py --editors. No hardware."""
from pathlib import Path
import re
import sys

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest


def populate(props, methods):
    # Exercise the editor's dynamic delegates against the actual bridge ranges.
    source = (Path(__file__).resolve().parents[2] / "src/ui/bridge/Colour.cpp").read_text("utf8")
    fields = re.findall(r'\{"(\w+)",\s*"[^"]+",\s*"[^"]+",\s*(-?[\d.]+)f?,\s*([\d.]+)f?,\s*([\d.]+)f?\}',
                        source.split("kColourParams[] = {")[1].split("};")[0])
    assert len(fields) >= 13
    props["colourParameters"] = [dict(name=k, label=k.capitalize(), min=float(lo), max=float(hi),
                                      step=float(step), defaultValue=0) for k, lo, hi, step in fields]
    color = props["colourState"]
    color.update({k: 0 for k, *_ in fields})
    color.update(index=0, exposure=.25, contrast=8, highlights=-23, shadows=12, whites=-4, blacks=-8,
                 saturation=7, vibrance=9, temperature=4, tint=-2, blackWhite=False, groupBypassMask=0,
                 curves=[[dict(x=0, y=0), dict(x=1, y=1)] for _ in range(4)],
                 curveSamples=[[0, 1] for _ in range(4)],
                 grading=[dict(hue=0, saturation=0, luminance=0) for _ in range(4)],
                 **{k: [0]*8 for k in ("mixerHue", "mixerSaturation", "mixerLuminance", "blackWhiteMix")})
    props["studioState"]["reference"].update(colors=[color.copy()], vsrStrength=80)
    props.update(sourceName="Studio preview  /  Test source", statusText="Test data",
                 srEnabled=True, srTargetIndex=2, videoSrQuality=1, vsrStrength=80,
                 srBackendChoices=[dict(id="rtx", label="RTX Video SR")],
                 fgBackendName="vfg", fgBackendChoices=[dict(id="vfg", label="NVIDIA VFG")],
                 fgEnabled=True, fgActive=True, fgMultiplier=2, vfgQuality=1,
                 vfgQualityChoices=[dict(id="1", label="High")],
                 fgMultiplierChoices=[dict(id=str(n), label=f"×{n}") for n in range(2, 5)],
                 videoHdrParams=dict(contrast=125, saturation=75, middleGray=44, peakNits=1000),
                 protectionEnabled=True,
                 protectionState=dict(feather=12, regions=[dict(index=0, left=.1, top=.2, right=.3, bottom=.4)]),
                 viewZoom=1.25, viewPanX=.5, viewPanY=.5)
    methods.update(srAlgorithmOf='return "rtx"', srTierOf='return 2', colourStateAt='return colourState',
                   srTierChoices='return [{id:"1",label:"Medium"},{id:"2",label:"High"},{id:"3",label:"Ultra"}]',
                   setNrLayerParameter='lastAction = Array.from(arguments).join("/")',
                   setColourParameter="""const result = Object.assign({},colourState)
                       result[arguments[0]] = arguments[1]
                       colourState = result
                       return true""")


def check_editors(win, player, layout, click, point, find, check_geometry):
    win.resize(1180, 800)
    QTest.qWait(120)
    click("tab-color")
    QTest.qWait(150)
    assert find("studio-color-grid").property("columns") == 1
    slider = find("colour-param-contrast")
    assert slider.width() > 270 and slider.property("value") == 8
    snapshot(win, "color")
    QTest.wheelEvent(win, point("colour-param-contrast"), QPoint(0, 120))
    QTest.qWait(40)
    assert slider.property("value") == 9
    click("reset-colour-param-contrast")
    assert slider.property("value") == 8
    click("tab-quality")
    QTest.qWait(120)
    snapshot(win, "effects")
    QTest.mouseMove(win, point("list-video-denoise"))
    QTest.qWait(510)
    for section in ["list-video-denoise", "list-anti-alias", "list-video-hdr", "list-beauty-stage",
                    "list-global-protection"]:
        group = find(section)
        assert group.setProperty("open", True), section
        QTest.qWait(50)
        if section == "list-global-protection":
            assert find("list-protection-feather").property("wheelStep") == 1
        group.setProperty("open", False)
    click("tab-audio")
    QTest.qWait(100)
    snapshot(win, "audio")
    QTest.wheelEvent(win, point("monitor-volume"), QPoint(0, 120))
    QTest.qWait(60)
    assert player.property("volume") == .25
    QTest.wheelEvent(win, point("monitor-volume"), QPoint(0, -120))
    QTest.qWait(60)
    assert player.property("volume") == .24
    click("tab-color")
    for index in (0, 1):
        find("colour-section-" + str(index)).setProperty("open", False)
    for index in range(2, 8):
        group = find("colour-section-" + str(index))
        assert group.setProperty("open", True)
        QTest.qWait(80)
        if index in (2, 3, 4):
            scroll = group.parentItem()
            while scroll.property("contentY") is None:
                scroll = scroll.parentItem()
            target = group.mapToItem(scroll, 0, 0).y() + scroll.property("contentY")
            scroll.setProperty("contentY", min(max(0, scroll.property("contentHeight") - scroll.height()), target))
            snapshot(win, {2: "curves", 3: "mixer", 4: "grading"}[index])
            scroll.setProperty("contentY", 0)
        group.setProperty("open", False)
    for index in (0, 1):
        find("colour-section-" + str(index)).setProperty("open", True)
    click("dock-bottom")
    layout.setProperty("bottomSize", 382)
    for width, columns in [(1180, 3), (850, 2), (650, 1)]:
        win.resize(width, 800)
        for tab, key in [("color", "color"), ("quality", "effects"), ("fg", "fg"), ("display", "display")]:
            click("tab-" + tab)
            QTest.qWait(80)
            check_geometry()
            grid = find("studio-" + key + "-grid")
            assert grid.property("columns") == columns, (key, width, grid.width(), grid.property("columns"))
            if columns == 3:
                snapshot(win, key + "-bottom")
            if tab == "display":
                for axis in ["panx", "pany", "zoom"]:
                    control = find("display-view-" + axis)
                    assert control.isVisible() and control.property("inputScale") == 100
                    assert control.property("wheelStep") == .01
        click("tab-audio")
        check_geometry()
    win.setProperty("testPalette", "light")
    win.resize(1180, 800)
    click("tab-color")
    QTest.qWait(120)
    snapshot(win, "light")
    win.setProperty("testPalette", "classic")
    QTest.qWait(60)


def snapshot(win, name):
    if "--shots" in sys.argv:
        target = Path(sys.argv[sys.argv.index("--shots") + 1])
        QTest.mouseMove(win, QPoint(400, 140))
        QTest.qWait(260)
        assert win.grabWindow().save(str(target / f"Studio-editor-{name}.png"))


def check_windows(engine, create, player, items):
    def find(name):
        return next(i for i in items(win.contentItem()) if i.objectName() == name)

    def click(name):
        item = find(name)
        assert item.isVisible(), name
        pos = item.mapToScene(item.boundingRect().center()).toPoint()
        QTest.mouseMove(win, pos)
        QTest.qWait(40)
        QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, pos)
        QTest.qWait(80)

    player.setProperty("nrLayers", [dict(
        index=5, id=7, enabled=True, runtime=2, sizePolicy=1, intensity=.24, skin=1, tone=1,
        style=1, structure=1, autoMask=False, uiCorrection=False, temporal=False, total=1,
        brighten=1, darken=1, color=1, luminance=1, labModel=0, performance=True,
        manualSize=False, residualStack=False, antiFlicker=0, stackAvailable=False)])
    owner = create("import QtQuick\nWindow {visible:true; width:1024; height:680}")
    engine.rootContext().setContextProperty("studioOwner", owner)
    win = create("""import QtQuick
import Veyra 1.0
NrTuningWindow { owner: studioOwner; visible: true; targetNodeIndex: 5 }""")
    win.show()
    win.resize(1060, 590)
    QTest.qWait(250)
    assert find("nr-pad-plane-select").isVisible()
    assert not find("nr-pad-planes").isVisible()
    snapshot(win, "nr")
    assert find("nr-studio-intensity").property("resetAmount") == .85
    click("studio-reset-nr-studio-intensity")
    assert player.property("lastAction") == "5/intensity/0.85", player.property("lastAction")
    for width in [760, 1460]:
        win.resize(width, 620)
        for tab in ["core", "detail", "guard", "neural", "pipeline"]:
            win.setProperty("activeSection", tab)
            QTest.qWait(55)
            if tab == "core":
                planes = find("nr-pad-planes")
                assert planes.isVisible() and planes.width() >= planes.implicitWidth()
    for window in (win, owner):
        window.close()
        window.deleteLater()

    player.setProperty("nodeMode", 1)
    player.setProperty("chain", [dict(index=i, id=i+2, x=x, y=48, type=t, label=name, enabled=True)
                                 for i, (name, t, x) in enumerate([("Color", "color", 145),
                                     ("RTX SR", "sr", 584), ("VFG ×2", "frame-generation", 922)])])
    player.setProperty("nodeAnchors", dict(output=dict(x=1350, y=48), input=dict(x=-180, y=48)))
    player.setProperty("nodeConnections", [{"from": a, "to": b} for a, b in [(0, 2), (2, 3), (3, 4), (4, 1)]])
    win = create("""import QtQuick
import Veyra 1.0
import "."
Window {
    color: Theme.studioSurface
    visible: true; width: 1260; height: 900
    property string shownPage: "node"
    property string leavingPage: ""
    property bool fullscreen: false
    property bool maximized: false
    property bool diagnostics: false
    Item {
        id: homeArea
        anchors.fill: parent
        NodePage {
            home: homeArea; pageId: "node"; topChromeInset: 34
            onRequestDiagnostics: diagnostics = true
        }
    }
    StudioTitleBar { width: parent.width; player: veyra; currentPage: "node" }
}""")
    QTest.qWait(300)
    click("node-fit")
    assert find("node-meters").isVisible()
    click("studio-gpu")
    assert win.property("diagnostics")
    snapshot(win, "nodes")
    win.resize(740, 650)
    QTest.qWait(120)
    assert not find("node-meters").isVisible()
    win.close()
    win.deleteLater()

    player.setProperty("sourceKind", "screen")
    player.setProperty("sourceWidth", 1920)
    player.setProperty("sourceHeight", 1080)
    win = create("""import QtQuick
import Veyra 1.0
Window {
    visible: true; width: 490; height: 360
    ScreenCropEditor { editing: true; hostRect: Qt.rect(0,0,490,360) }
}""")
    QTest.qWait(80)
    apply = find("screen-crop-apply")
    assert apply.isVisible() and apply.mapToScene(apply.boundingRect().topRight()).x() <= win.width()
    win.close()
    win.deleteLater()

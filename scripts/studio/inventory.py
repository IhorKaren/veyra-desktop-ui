"""Read a pinned upstream Git tree, independent of local Studio edits. Python 3.10+."""
import argparse
import csv
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "c1f37dad1611def4bb9c6b5d4c31aa4727779ef7"
PREFS = "src/ui/bridge/Preferences.cpp"
PAGE = "qml/Veyra/SettingsPage.qml"


def git(*args, **kwargs):
    return subprocess.run(["git", *args], cwd=ROOT, stdout=subprocess.PIPE,
                          check=True, **kwargs).stdout


def sources(revision):
    paths = git("ls-tree", "-r", "--name-only", revision, "--", "qml", "include/veyra/ui",
                "src/ui", "i18n/catalog.json", "apps/veyra-qml/main.cpp",
                "include/veyra/engine/EffectChain.h", "include/veyra/engine/EnhancementSettings.h")
    files = [p for p in paths.decode().splitlines()
             if p.endswith((".js", ".qml", ".h", ".json")) or p in (PREFS, "apps/veyra-qml/main.cpp")]
    batch = "".join(revision + ":" + p + "\n" for p in files)
    blobs = git("cat-file", "--batch", input=batch.encode())
    start = 0
    for p in files:
        end = blobs.index(b"\n", start)
        length = int(blobs[start:end].split()[-1])
        start = end + 1
        yield p, blobs[start:start+length].decode("utf-8-sig")
        start += length + 1


def inventory(files):
    catalog = json.loads(files["i18n/catalog.json"])["entries"]
    en = {it["zh"]: it["en"] for it in catalog if it.get("en")}
    rows = []
    def add(kind, area, item, detail, path, line, target=""):
        rows.append([kind, area, item, detail, path, line, target])
    components = {Path(p).stem: p for p in files if p.endswith((".qml", ".js"))}
    if len(components) != sum(p.endswith((".qml", ".js")) for p in files):
        raise ValueError("Duplicate QML or JS stems. Use full paths in the workflow map.")
    destinations = defaultdict(list)
    with (ROOT / "docs/studio/features.tsv").open(encoding="utf8") as table:
        for r in csv.reader(table, delimiter="\t"):
            if not r or r[0] == "Area":
                continue
            area, title, dest, stage, names, test = r
            owners = names.split()
            for name in owners:
                destinations[name].append(stage + " · " + dest)
            add("Flows", area, title, test, components[owners[0]], 1, stage + " · " + dest)
            rows[-1].append([components[name] for name in owners[1:]])
    missing = components.keys() - destinations.keys()
    stale = destinations.keys() - components.keys()
    if missing or stale:
        raise ValueError(f"Map all components first. Unmapped {sorted(missing)}, stale {sorted(stale)}")
    refs = defaultdict(set)
    prefs = {}
    sections = dict(re.findall(r'\{\s*id:\s*"(\w+)",\s*label:\s*qsTr\("([^"]+)"',files[PAGE].split("].filter",1)[0]))
    mapped_sections = set()
    for name, p in sorted(components.items()):
        dest = " / ".join(destinations[name])
        add("Files", name, Path(p).name, " · ".join(destinations[name]), p, 1)
        section = name
        for line, raw in enumerate(files[p].splitlines(), 1):
            if raw.lstrip().startswith(("//", "*", "/*")):
                continue
            if p == PAGE:
                # The shared OBS restart confirmation sits after the sponsor panel.
                if "id: obsRestart" in raw:
                    section = en.get(sections["compat"], sections["compat"])
                    dest = "S5 · Settings / " + section
                sec = re.search(r'\bid:\s*sec(\w+)',raw)
                if sec:
                    code = sec[1].lower()
                    mapped_sections.add(code)
                    zh = next((v for k,v in sections.items() if k.lower()==code),code)
                    section = en.get(zh,zh)
                    dest = "S5 · Settings / " + section
                    add("Settings",section,section,"Section · "+sec[0],p,line,dest)
            for k in re.findall(r'\bveyra\.(\w+)',raw):
                refs[k].add(name)
            for k in re.findall(r'\bveyra\.(?:preferences\.|setPreference\(")(\w+)',raw):
                prefs.setdefault(k,("UI reference",p,line))
            strings = []
            for hit in re.finditer(r'\bqsTr\("((?:[^"\\]|\\.)*)"', raw):
                try:
                    zh = json.loads('"'+hit[1]+'"')
                except ValueError:
                    zh = hit[1]
                text = en.get(zh,zh).replace("\n"," ").strip()
                if text not in strings and text:
                    strings.append(text)
            if strings:
                role = re.search(r'\b(label|title|text|hint|tip|options|description|subtitle|message|caption|summary|name|value)\s*:',raw)
                label = role[1] if role else "UI"
                key = re.search(r'\b(?:id|key|objectName):\s*"([^"]+)"',raw)
                detail = label + (" · " + key[1] if key else "")
                # The navigation heading and labels are indexed separately from the section contents.
                kind = "Settings" if p == PAGE and section != name else "UI text"
                add(kind, section, " · ".join(strings), detail, p,line,dest)
            for m in re.finditer(r'\bobjectName:\s*"([^"]+)"', raw):
                add("Selectors",section,m[1],raw.strip()[:145],p,line,dest)
            for m in re.finditer(r'\bsequence:\s*"([^"]+)"',raw):
                add("Key bindings",name,m[1],"Literal shortcut",p,line,dest)

    if not sections or mapped_sections != set(sections):
        raise ValueError("Check Settings navigation against section owners: " + str(mapped_sections ^ set(sections)))
    src = files[PREFS]
    for block, pattern in [("ranges",r'\{"(\w+)",\s*\{([^}]+)\}'), ("flags",r'"(\w+)"')]:
        start = src.index(" "+block+"{")
        stop = src.index("};",start)
        for m in re.finditer(pattern,src[start:stop]):
            info = "Range · "+m[2] if block=="ranges" else "Boolean flag"
            prefs[m[1]]=(info,PREFS,src.count("\n",0,start+m.start())+1)
    for n,raw in enumerate(src.splitlines(),1):
        for key in re.findall(r'\bkey == QLatin1String\("(\w+)"\)',raw):
            if key not in prefs or prefs[key][0]=="UI reference":
                prefs[key]=("Validated by C++",PREFS,n)
    for key,(info,p,n) in sorted(prefs.items()):
        add("Preferences","Stored keys",key,info,p,n,"Keep key, type and validation")
    start = src.index("static const QVariantMap d{",src.index("shortcutDefaults()"))
    for m in re.finditer(r'\{"(\w+)", "([^"]+)"\}',src[start:src.index("};",start)]):
        add("Shortcuts","Customizable",m[1],m[2],PREFS,src.count("\n",0,start+m.start())+1,"S1 · Keep user mapping")
    start = src.index("QStringList reserved{")
    for m in re.finditer(r'"([^"]+)"',src[start:src.index("};",start)]):
        add("Key bindings","Reserved",m[1],"Cannot be reassigned",PREFS,src.count("\n",0,start+m.start())+1)

    for p,content in files.items():
        if p.endswith(".h"):
            for m in re.finditer(r'^[ \t]*Q_(PROPERTY|INVOKABLE)\s*(\([^)]*\)|[^;{]+)',content,re.M):
                decl = " ".join(m[2].split())
                prop = m[1]=="PROPERTY"
                field = re.search(r'\b(\w+)\s+(?:READ|MEMBER)\b' if prop else r'\b(\w+)\s*\(',decl)
                if not field:
                    raise ValueError(p+" "+decl)
                usage = sorted(refs.get(field[1],[])) if p.endswith("/QmlPlayerBridge.h") else []
                add("Properties" if prop else "Methods",Path(p).stem,field[1],decl,p,
                    content.count("\n",0,m.start())+1,", ".join(usage))
            for enum in ("EffectType","FrameGenerationBackend"):
                match = re.search(r'enum class '+enum+r'\b[^{]*\{([^}]+)\}',content)
                if not match:
                    continue
                for m in re.finditer(r'\b(\w+)\s*(?:=\s*\d+)?\s*(?=,|$)',re.sub(r'//[^\n]*','',match[1])):
                    if m[1]!="Count":
                        add("Engine",enum,m[1],"Declared type, hardware and build gates apply",p,
                            content.count("\n",0,match.start(1))+1+match[1][:match[1].find(m[1])].count("\n"),"S3 · Effects")
    cli="apps/veyra-qml/main.cpp"
    seen=set()
    for n,raw in enumerate(files[cli].splitlines(),1):
        if raw.strip().startswith("//"):
            continue
        for key in re.findall(r'"(--[a-z0-9.-]+)=?"',raw):
            if key not in seen:
                add("CLI","Player",key,"Launch, internal or test option",cli,n,"Keep parser semantics")
                seen.add(key)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref",default=BASE)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    rev=git("rev-parse","--verify",args.ref+"^{commit}").decode().strip()
    data=inventory(dict(sources(rev)))
    print(rev,Counter(r[0] for r in data))
    args.out.mkdir(parents=True,exist_ok=True)
    page = Path(__file__).with_name("inventory.html").read_text(encoding="utf8")
    payload = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    (args.out/"Veyra-Inventory.html").write_text(page.replace("@REV@",rev).replace("@DATA@",payload),encoding="utf8")


if __name__ == "__main__":
    main()

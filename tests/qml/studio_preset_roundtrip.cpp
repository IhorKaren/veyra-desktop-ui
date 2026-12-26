// Link the upstream preset implementation, without opening the Qt player.
// Argument must be a NEW disposable directory. Never load a user library.
#include "veyra/ui/StudioComparison.h"
#ifdef NDEBUG
#error Run this test with assertions enabled
#endif
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <map>

int main(int argc, char** argv) {
    using namespace veyra;
    using namespace veyra::engine;
    using Comparison = ui::StudioComparison;
    namespace fs = std::filesystem;
    if (argc != 2 || !fs::create_directory(argv[1])) return 2;
    const fs::path dir(argv[1]);
    EnhancementSettings live;
    live.nr = true;
    live.model.intensity = .85f;
    live.color.enabled = true;
    live.color.contrast = 8;
    live.vsrStrength = 65;
    live.audioSync = AudioSyncMode::Manual;
    live.audioOffsetMs = 37;
    auto chain = toChain(live);
    auto capture = [&](PresetEntry& p) { Comparison::captureFields(p, chain, live); };
    auto apply = [&](const PresetEntry& p) {
        return PresetLibrary::applyToChain(p, chain, live).accepted;
    };
    PresetLibrary library(dir / "library");
    library.setIncludeBuiltins(false);
    assert(library.load());
    PresetEntry full;
    full.name = L"Studio test";
    full.contents = kPresetAllContent;
    capture(full);
    assert(library.put(full));
    const auto file = dir / "test.vpreset";
    assert(library.exportEntry(0, file));
    PresetLibrary imported(dir / "import");
    imported.setIncludeBuiltins(false);
    std::wstring name;
    assert(imported.load() && imported.importFile(file, name));
    assert(name == full.name && imported.entries().size() == 1);
    const auto snapshot = [&]() {
        std::map<fs::path, std::string> files;
        for (const auto& file : fs::directory_iterator(dir)) {
            std::ifstream input(file.path(), std::ios::binary);
            assert(input);
            files[file.path()] = std::string(std::istreambuf_iterator<char>(input), {});
        }
        return files;
    };
    const auto before = snapshot();
    assert(before.size() >= 3);
    const auto& b = imported.entries().front();
    assert(b.contents == kPresetAllContent && b.audioOffsetMs == 37);
    live.color.contrast = -11;
    live.model.intensity = .24f;
    live.vsrStrength = 90;
    live.audioOffsetMs = -60;
    live.audioSync = AudioSyncMode::Off;
    chain = toChain(live);
    Comparison ab;
    assert(ab.select(1, &b, capture, apply));
    assert(live.color.contrast == 8 && live.vsrStrength == 65);
    assert(live.nr && live.model.intensity == .85f);
    assert(live.audioOffsetMs == -60 && live.audioSync == AudioSyncMode::Off);
    live.color.contrast = 12;
    live.model.intensity = .7f;
    chain = toChain(live);
    assert(ab.select(0, nullptr, capture, apply));
    assert(live.color.contrast == -11 && live.vsrStrength == 90);
    assert(live.model.intensity == .24f);
    assert(ab.select(1, nullptr, capture, apply));
    assert(live.color.contrast == 12 && live.vsrStrength == 65);
    assert(live.model.intensity == .7f);
    PresetEntry grade = b;
    grade.contents = presetContentMask(PresetContent::Color);
    grade.color.contrast = 17;
    assert(ab.select(0, &grade, capture, apply));
    assert(live.color.contrast == 17 && live.vsrStrength == 65 && live.audioOffsetMs == -60);
    assert(live.model.intensity == .7f);
    assert(snapshot() == before && b.color.contrast == 8);
    assert(apply(b) && live.audioOffsetMs == 37 && live.audioSync == AudioSyncMode::Manual);
    std::puts("Studio preset export/import, full/partial A/B and ordinary audio OK");
}

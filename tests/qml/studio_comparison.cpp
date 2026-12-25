// Standalone test. No QGuiApplication, player, file-backed library or capture device.
#include "veyra/ui/StudioComparison.h"
#ifdef NDEBUG
#error Run this test with assertions enabled
#endif
#include <cassert>
#include <cstdio>

int main() {
    using namespace veyra;
    using Comparison = ui::StudioComparison;
    using Picture = Comparison::Picture;
    Comparison ab;
    auto b = std::make_unique<Picture>();
    b->contents = engine::kPresetAllContent;
    b->fg.multiplier = 3;
    unsigned live = 2;
    int applications = 0;
    auto capture = [&](Picture& snapshot) {
        assert(snapshot.contents == Comparison::pictureMask);
        snapshot.fg.multiplier = live;
    };
    auto apply = [&](const Picture& entry) {
        assert(!(entry.contents & engine::presetContentMask(engine::PresetContent::Audio)));
        ++applications;
        live = entry.fg.multiplier;
        return true;
    };
    assert(!ab.select(-1, b.get(), capture, apply));
    assert(!ab.select(2, b.get(), capture, apply));
    assert(!ab.select(1, nullptr, capture, apply));
    assert(ab.select(0, nullptr, capture, apply) && applications == 0);
    b->kind = engine::ChainMode::Node;
    assert(!ab.select(1, b.get(), capture, apply));
    b->kind = engine::ChainMode::List;
    b->contents = engine::presetContentMask(engine::PresetContent::Audio);
    assert(!ab.select(1, b.get(), capture, apply));
    b->contents = engine::kPresetAllContent | 128;
    assert(!ab.select(1, b.get(), capture, apply) && applications == 0);
    b->contents = engine::kPresetAllContent;
    assert(ab.select(1, b.get(), capture, apply));
    assert(b->contents == engine::kPresetAllContent && live == 3 && ab.active() == 1);
    live = 4;
    assert(!ab.select(0, b.get(), capture, [](const auto&) { return false; }));
    assert(ab.active() == 1 && ab.saved(0)->fg.multiplier == 2 && live == 4);
    b.reset();
    assert(ab.select(0, nullptr, capture, apply) && live == 2);
    live = 5;
    assert(ab.select(1, nullptr, capture, apply) && live == 4);
    assert(ab.select(0, nullptr, capture, apply) && live == 5);
    ab.clear();
    assert(ab.active() == 0 && !ab.saved(0) && !ab.saved(1));
    std::puts("Studio A/B session OK");
}

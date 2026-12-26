#pragma once
#include "veyra/engine/PresetLibrary.h"
#include <array>
#include <memory>
#include <utility>

namespace veyra::ui {

// Session only. The live editor owns the active picture until we leave it.
// A saved library index is never retained across events.
class StudioComparison {
public:
    using Picture = engine::PresetEntry;
    static constexpr uint32_t pictureMask =
        engine::kPresetAllContent & ~engine::presetContentMask(engine::PresetContent::Audio);

    // Both Save as and a session snapshot must carry the same tuning fields.
    // The caller supplies the name, contents and optional node document.
    static void captureFields(Picture& entry, const engine::EffectChain& chain,
                              const engine::EnhancementSettings& settings) {
        entry.chain = chain;
        entry.globals = engine::ChainGlobalSettings::capture(settings);
        entry.color = settings.color;
        entry.fg.multiplier = settings.multiplier;
        entry.fg.backend = settings.frameGenerationBackend;
        entry.fg.vfgQuality = settings.vfgQuality;
        entry.audioSync = settings.audioSync;
        entry.audioOffsetMs = settings.audioOffsetMs;
        entry.flow = engine::PresetFlowSettings::capture(settings);
        if (entry.contents & (engine::presetContentMask(engine::PresetContent::Chain) |
                              engine::presetContentMask(engine::PresetContent::FrameGeneration) |
                              engine::presetContentMask(engine::PresetContent::Flow)))
            entry.tuning = engine::PresetTuning::capture(settings);
    }

    int active() const { return active_; }
    const Picture* saved(int side) const {
        return valid(side) ? pictures_[size_t(side)].get() : nullptr;
    }
    void clear() {
        active_ = 0;
        pictures_ = {};
    }

    // Capture before applying. Commit the slot change only after validation,
    // so a refused preset leaves both slots and the live editor intact.
    template<class Capture, class Apply>
    bool select(int side, const Picture* replacement, Capture capture, Apply apply) {
        if (!valid(side)) return false;
        if (!replacement && side == active_) return true;
        const Picture* target = replacement ? replacement : saved(side);
        if (!target || target->kind != engine::ChainMode::List ||
            (target->contents & ~engine::kPresetAllContent) || !(target->contents & pictureMask)) return false;
        auto requested = std::make_unique<Picture>(*target);
        requested->contents &= pictureMask;
        std::unique_ptr<Picture> outgoing;
        if (side != active_) {
            outgoing = std::make_unique<Picture>();
            outgoing->contents = pictureMask;
            capture(*outgoing);
        }
        if (!apply(*requested)) return false;
        if (side != active_) pictures_[size_t(active_)] = std::move(outgoing);
        pictures_[size_t(side)] = std::move(requested);
        active_ = side;
        return true;
    }

private:
    static bool valid(int side) { return side == 0 || side == 1; }
    std::array<std::unique_ptr<Picture>, 2> pictures_;
    int active_ = 0;
};
} // namespace veyra::ui

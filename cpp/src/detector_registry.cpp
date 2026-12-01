#include "detector.hpp"

namespace ninja {

void DetectorRegistry::add(std::unique_ptr<Detector> detector) {
    detectors_.push_back(std::move(detector));
}

std::map<std::string, std::vector<Finding>> DetectorRegistry::runAll(const Context& ctx) const {
    std::map<std::string, std::vector<Finding>> result;
    for (const auto& d : detectors_) {
        result[d->name()] = d->detect(ctx);
    }
    return result;
}

} // namespace ninja

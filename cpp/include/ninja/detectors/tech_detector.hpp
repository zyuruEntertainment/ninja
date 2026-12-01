#pragma once
#include "context.hpp"
#include "detector.hpp"

namespace ninja {

class TechDetector : public Detector {
public:
    std::string name() const override { return "technologies"; }
    std::vector<Finding> detect(const Context& ctx) const override;
};

} // namespace ninja

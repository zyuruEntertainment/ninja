#pragma once
#include "context.hpp"
#include "detector.hpp"

namespace ninja {

class SocialDetector : public Detector {
public:
    std::string name() const override { return "social_links"; }
    std::vector<Finding> detect(const Context& ctx) const override;
};

} // namespace ninja

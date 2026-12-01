#pragma once
#include "context.hpp"
#include "detector.hpp"

namespace ninja {

class ContactDetector : public Detector {
public:
    std::string name() const override { return "contacts"; }
    std::vector<Finding> detect(const Context& ctx) const override;
};

} // namespace ninja

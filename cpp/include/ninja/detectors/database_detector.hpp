#pragma once
#include "context.hpp"
#include "detector.hpp"

namespace ninja {

class DatabaseDetector : public Detector {
public:
    std::string name() const override { return "databases"; }
    std::vector<Finding> detect(const Context& ctx) const override;
};

} // namespace ninja

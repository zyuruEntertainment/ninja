#pragma once
#include "context.hpp"
#include "detector.hpp"

namespace ninja {

class LanguageDetector : public Detector {
public:
    std::string name() const override { return "programming_languages"; }
    std::vector<Finding> detect(const Context& ctx) const override;
};

} // namespace ninja

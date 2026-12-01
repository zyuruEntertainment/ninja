#pragma once
#include "context.hpp"
#include "detector.hpp"

namespace ninja {

class ContentLanguageDetector : public Detector {
public:
    std::string name() const override { return "content_language"; }
    std::vector<Finding> detect(const Context& ctx) const override;
};

} // namespace ninja

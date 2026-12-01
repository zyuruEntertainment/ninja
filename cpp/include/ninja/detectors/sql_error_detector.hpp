#pragma once
#include "detector.hpp"
#include <string>
#include <vector>

namespace ninja {

class SqlErrorDetector : public Detector {
public:
    std::string name() const override { return "sql_error"; }
    std::vector<Finding> detect(const Context& ctx) const override;
};

} // namespace ninja

#pragma once
#include "context.hpp"
#include <memory>
#include <map>
#include <string>
#include <vector>

namespace ninja {

class DetectorRegistry {
public:
    void add(std::unique_ptr<Detector> detector);
    std::map<std::string, std::vector<Finding>> runAll(const Context& ctx) const;
    std::size_t size() const { return detectors_.size(); }

private:
    std::vector<std::unique_ptr<Detector>> detectors_;
};

} // namespace ninja

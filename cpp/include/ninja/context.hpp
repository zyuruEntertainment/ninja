#pragma once
#include <string>
#include <map>
#include <vector>

namespace ninja {

struct Finding {
    std::string name;
    std::string category;
    double confidence = 1.0;
    std::string evidence;
};

struct Context {
    std::string url;
    std::string final_url;
    int status_code = 0;
    std::map<std::string, std::string> headers;
    std::map<std::string, std::string> cookies;
    std::string title;
    std::string html;
    std::vector<std::string> tech_names;
};

class Detector {
public:
    virtual ~Detector() = default;
    virtual std::string name() const = 0;
    virtual std::vector<Finding> detect(const Context& ctx) const = 0;
};

} // namespace ninja

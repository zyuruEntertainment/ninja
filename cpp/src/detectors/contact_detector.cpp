#include "detectors/contact_detector.hpp"
#include "json_escape.hpp"
#include <algorithm>
#include <cctype>
#include <regex>
#include <set>
#include <string>
#include <vector>

namespace ninja {

std::vector<Finding> ContactDetector::detect(const Context& ctx) const {
    std::string haystack = ctx.html;
    if (haystack.size() > 150000) haystack.resize(150000);
    std::vector<Finding> out;
    std::set<std::string> seen;

    std::regex emailRe(R"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})");
    auto eb = std::sregex_iterator(haystack.begin(), haystack.end(), emailRe);
    auto ee = std::sregex_iterator();
    for (auto it = eb; it != ee; ++it) {
        std::string v = it->str();
        if (seen.count("email:" + v)) continue;
        seen.insert("email:" + v);
        out.push_back({v, "Email", 0.9, ""});
        if (out.size() > 200) break;
    }

    // tel: links
    std::regex telRe(R"(tel:([+\d\s().-]{8,}))", std::regex::icase);
    auto tb = std::sregex_iterator(haystack.begin(), haystack.end(), telRe);
    auto te = std::sregex_iterator();
    for (auto it = tb; it != te; ++it) {
        std::string v = it->str(1);
        // trim
        while (!v.empty() && (v.front() == ' ')) v.erase(v.begin());
        while (!v.empty() && (v.back() == ' ')) v.pop_back();
        std::string digits;
        for (char c : v) if (std::isdigit(static_cast<unsigned char>(c))) digits += c;
        if (digits.size() < 8) continue;
        if (seen.count("phone:" + v)) continue;
        seen.insert("phone:" + v);
        out.push_back({v, "Phone", 0.7, ""});
    }

    // labeled phone numbers: phone/tel/call followed by number
    std::regex labeledRe(R"((?:phone|tel|call|mobile|fax)[^<]{0,30}?(\+?\d[\d\s().-]{7,}\d))", std::regex::icase);
    auto lb = std::sregex_iterator(haystack.begin(), haystack.end(), labeledRe);
    auto le = std::sregex_iterator();
    for (auto it = lb; it != le; ++it) {
        std::string v = it->str(1);
        std::string digits;
        for (char c : v) if (std::isdigit(static_cast<unsigned char>(c))) digits += c;
        if (digits.size() < 8) continue;
        if (seen.count("phone:" + v)) continue;
        seen.insert("phone:" + v);
        out.push_back({v, "Phone", 0.7, ""});
    }

    return out;
}

} // namespace ninja

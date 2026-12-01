#include "detectors/social_detector.hpp"
#include "json_escape.hpp"
#include <regex>
#include <set>
#include <string>
#include <vector>

namespace ninja {

std::vector<Finding> SocialDetector::detect(const Context& ctx) const {
    std::string haystack = ctx.html;
    if (haystack.size() > 150000) haystack.resize(150000);
    // append url

    haystack += "\n" + ctx.url + "\n" + ctx.final_url;

    struct Pat { const char* name; const char* regex; };
    Pat pats[] = {
        {"Twitter/X", "(?:twitter|x)\\.com/[A-Za-z0-9_.]+"},
        {"Facebook", "facebook\\.com/[A-Za-z0-9_.]+"},
        {"Instagram", "instagram\\.com/[A-Za-z0-9_.]+"},
        {"LinkedIn", "linkedin\\.com/(?:company|in)/[A-Za-z0-9_-]+"},
        {"YouTube", "youtube\\.com/(?:c/|channel/|user/|@)[A-Za-z0-9_-]+"},
        {"GitHub", "github\\.com/[A-Za-z0-9_-]+"},
        {"TikTok", "tiktok\\.com/@[A-Za-z0-9_.]+"},
    };

    std::vector<Finding> out;
    std::set<std::string> seen; // need include set
    for (const auto& p : pats) {
        std::regex re(p.regex, std::regex::icase);
        std::smatch m;
        if (std::regex_search(haystack, m, re)) {
            std::string val = m.str(0);
            if (seen.count(p.name)) continue;
            seen.insert(p.name);
            out.push_back({p.name, "Social", 0.8, val});
        }
    }
    return out;
}

} // namespace ninja

#include "detectors/content_language_detector.hpp"
#include "json_escape.hpp"
#include <regex>
#include <string>

namespace ninja {

std::vector<Finding> ContentLanguageDetector::detect(const Context& ctx) const {
    std::string result = "unknown";

    // headers
    for (const auto& kv : ctx.headers) {
        if (toLower(kv.first) == "content-language") {
            result = kv.second;
            break;
        }
    }

    // html lang attribute
    if (result == "unknown") {
        std::regex re("<html[^>]*lang=[\"']?([^\"'>\\s]+)", std::regex::icase);
        std::smatch m;
        if (std::regex_search(ctx.html, m, re) && m.size() > 1) {
            result = m.str(1);
        }
    }

    // meta content-language / language / og:locale
    if (result == "unknown") {
        std::regex re("<meta[^>]*(?:name|property|http-equiv)=[\"']?(?:content-language|language|og:locale)[\"']?[^>]*content=[\"']?([^\"'>]+)", std::regex::icase);
        std::smatch m;
        if (std::regex_search(ctx.html, m, re) && m.size() > 1) {
            result = m.str(1);
        } else {
            std::regex re2("<meta[^>]*content=[\"']?([^\"'>]+)[\"']?[^>]*(?:name|property|http-equiv)=[\"']?(?:content-language|language|og:locale)", std::regex::icase);
            std::smatch m2;
            if (std::regex_search(ctx.html, m2, re2) && m2.size() > 1) {
                result = m2.str(1);
            }
        }
    }

    // fallback heuristic
    if (result == "unknown") {
        std::string text = ctx.html;
        if (text.size() > 100000) text.resize(100000);
        // strip tags
        std::regex tagRe("<[^>]+>");
        text = std::regex_replace(text, tagRe, " ");
        std::string low = toLower(text);
        struct Hint { const char* code; const char* words[6]; };
        Hint hints[] = {
            {"id", {" yang ", " dan ", " dengan ", " untuk ", " adalah ", " tidak "}},
            {"en", {" the ", " and ", " with ", " for ", " is ", " not "}},
            {"es", {" el ", " la ", " y ", " con ", " para ", " es "}},
            {"fr", {" le ", " la ", " et ", " avec ", " pour ", " est "}},
            {"de", {" der ", " die ", " und ", " mit ", " fur ", " ist "}},
            {"pt", {" o ", " a ", " e ", " com ", " para ", " e "}},
        };
        int bestScore = 0;
        const char* best = "unknown";
        for (const auto& h : hints) {
            int score = 0;
            for (int i = 0; i < 6; ++i) {
                std::string w = h.words[i];
                size_t pos = 0;
                while ((pos = low.find(w, pos)) != std::string::npos) { ++score; pos += w.size(); }
            }
            if (score > bestScore && score > 20) {
                bestScore = score;
                best = h.code;
            }
        }
        if (bestScore > 20) result = std::string(best) + " (guessed from text)";
    }

    double conf = (result.find("guessed") != std::string::npos) ? 0.5 : 0.9;
    return {{result, "Content Language", conf, ""}};
}

} // namespace ninja

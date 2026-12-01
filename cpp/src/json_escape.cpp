#include "json_escape.hpp"
#include <algorithm>
#include <cctype>
#include <cstdio>
#include <regex>

std::string jsonEscape(const std::string& input) {
    std::string out;
    out.reserve(input.size() + 16);
    for (unsigned char c : input) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (c < 0x20) {
                    char buf[8];
                    snprintf(buf, sizeof(buf), "\\u%04x", c);
                    out += buf;
                } else {
                    out += static_cast<char>(c);
                }
        }
    }
    return out;
}

std::string toLower(std::string s) {
    std::transform(s.begin(), s.end(), s.begin(),
                   [](unsigned char c){ return static_cast<char>(std::tolower(c)); });
    return s;
}

bool containsIgnoreCase(const std::string& haystack, const std::string& needle) {
    if (needle.empty()) return true;
    std::string h = toLower(haystack);
    std::string n = toLower(needle);
    return h.find(n) != std::string::npos;
}

std::string extractSignals(const std::string& html) {
    std::string out;
    out.reserve(std::min(html.size(), (std::size_t)200000));
    std::size_t i = 0;
    const std::size_t n = html.size();
    while (i < n) {
        std::size_t lt = html.find('<', i);
        if (lt == std::string::npos) break;
        // script
        if (lt + 7 <= n && toLower(html.substr(lt, 7)) == "<script") {
            std::size_t end = html.find("</script>", lt);
            if (end == std::string::npos) { i = n; break; }
            end += 9;
            if (end - lt <= 200000) out.append(html, lt, end - lt);
            out += "\n";
            i = end;
            continue;
        }
        // link
        if (lt + 5 <= n && toLower(html.substr(lt, 5)) == "<link") {
            std::size_t gt = html.find('>', lt);
            if (gt == std::string::npos) { i = n; break; }
            gt += 1;
            out.append(html, lt, gt - lt);
            out += "\n";
            i = gt;
            continue;
        }
        // meta
        if (lt + 5 <= n && toLower(html.substr(lt, 5)) == "<meta") {
            std::size_t gt = html.find('>', lt);
            if (gt == std::string::npos) { i = n; break; }
            gt += 1;
            out.append(html, lt, gt - lt);
            out += "\n";
            i = gt;
            continue;
        }
        // comment
        if (lt + 4 <= n && html.compare(lt, 4, "<!--") == 0) {
            std::size_t end = html.find("-->", lt);
            if (end == std::string::npos) { i = n; break; }
            end += 3;
            if (end - lt <= 10000) out.append(html, lt, end - lt);
            out += "\n";
            i = end;
            continue;
        }
        i = lt + 1;
    }
    if (out.size() > 200000) out.resize(200000);
    return out;
}

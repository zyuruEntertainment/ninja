#include "detectors/sql_error_detector.hpp"
#include "context.hpp"

#include <algorithm>
#include <string>
#include <vector>
#include <cctype>

namespace ninja {

namespace {
struct Sig { const char* pattern; const char* label; };

const Sig SIGS[] = {
    {"you have an error in your sql syntax", "MySQL"},
    {"warning: mysql", "MySQL"},
    {"supplied argument is not a valid mysql", "MySQL"},
    {"mysql_fetch", "MySQL"},
    {"mysql_num_rows", "MySQL"},
    {"postgresql query failed", "PostgreSQL"},
    {"pg_query", "PostgreSQL"},
    {"pg_exec", "PostgreSQL"},
    {"unterminated quoted string", "PostgreSQL"},
    {"ora-0", "Oracle"},
    {"oracle error", "Oracle"},
    {"quoted string not properly terminated", "Oracle"},
    {"microsoft ole db provider for sql server", "MSSQL"},
    {"unclosed quotation mark after the character string", "MSSQL"},
    {"incorrect syntax near", "MSSQL"},
    {"mssql_query", "MSSQL"},
    {"sqlite_error", "SQLite"},
    {"sqlite3::", "SQLite"},
    {"sql syntax", "Generic SQL"},
    {"syntax error", "Generic SQL"},
};

std::string toLower(const std::string& s) {
    std::string out = s;
    std::transform(out.begin(), out.end(), out.begin(), [](unsigned char c){ return std::tolower(c); });
    return out;
}

std::string snippet(const std::string& text, std::size_t pos, std::size_t len) {
    std::size_t start = (pos > 40) ? pos - 40 : 0;
    std::size_t end = std::min(text.size(), pos + len + 40);
    std::string s = text.substr(start, end - start);
    // collapse whitespace
    std::string out;
    bool ws = false;
    for (char c : s) {
        if (c == '\n' || c == '\r' || c == '\t' || c == ' ') {
            if (!ws) out += ' ';
            ws = true;
        } else {
            out += c;
            ws = false;
        }
    }
    return out;
}
}

std::vector<Finding> SqlErrorDetector::detect(const Context& ctx) const {
    std::vector<Finding> out;
    std::string haystack = ctx.html;
    for (const auto& kv : ctx.headers) haystack += "\n" + kv.second;
    std::string lower = toLower(haystack);

    std::vector<std::string> seenLabels;
    for (const auto& sig : SIGS) {
        std::string pat = toLower(sig.pattern);
        std::string label = sig.label;
        if (label == "Generic SQL" && !seenLabels.empty()) continue;
        if (std::find(seenLabels.begin(), seenLabels.end(), label) != seenLabels.end()) continue;
        std::size_t pos = lower.find(pat);
        if (pos != std::string::npos) {
            seenLabels.push_back(label);
            Finding f;
            f.name = label + " SQL error";
            f.category = "sql_errors";
            f.confidence = 0.85;
            f.evidence = snippet(haystack, pos, pat.size());
            out.push_back(f);
        }
    }

    // Also flag URL parameters that look like injection points
    if (ctx.url.find('=') != std::string::npos) {
        // heuristic: if any sql error found, mark url as injectable-ish
        if (!out.empty()) {
            Finding f;
            f.name = "Potential SQL injection point";
            f.category = "sql_injection";
            f.confidence = 0.6;
            f.evidence = ctx.url;
            out.push_back(f);
        }
    }
    return out;
}

} // namespace ninja

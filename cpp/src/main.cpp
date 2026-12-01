#include "context.hpp"
#include "detector.hpp"
#include "detectors/tech_detector.hpp"
#include "detectors/language_detector.hpp"
#include "detectors/database_detector.hpp"
#include "detectors/content_language_detector.hpp"
#include "detectors/social_detector.hpp"
#include "detectors/contact_detector.hpp"
#include "detectors/sql_error_detector.hpp"
#include "json_escape.hpp"

#include <cstdint>
#include <iostream>
#include <sstream>
#include <map>
#include <string>
#include <vector>

namespace {

bool readExact(std::istream& in, char* buf, std::size_t n) {
    in.read(buf, static_cast<std::streamsize>(n));
    return static_cast<std::size_t>(in.gcount()) == n;
}

std::string readSection(std::istream& in) {
    uint32_t len = 0;
    if (!readExact(in, reinterpret_cast<char*>(&len), 4)) return "";
    std::string s(len, '\0');
    if (len > 0 && !readExact(in, s.data(), len)) return "";
    return s;
}

} // namespace

int main(int argc, char** argv) {
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--version" || arg == "-V") {
            std::cout << "ninja_core 1.1.0\n";
            return 0;
        }
    }

    char magic[7];
    if (!readExact(std::cin, magic, 7)) {
        std::cerr << "bad input: missing magic\n";
        return 1;
    }
    std::string magicStr(magic, 7);
    if (magicStr != std::string("NINJA1\0", 7)) {
        std::cerr << "bad magic\n";
        return 1;
    }

    std::vector<std::string> sections;
    for (int i = 0; i < 6; ++i) {
        sections.push_back(readSection(std::cin));
    }
    // sections: 0 url, 1 final_url, 2 headers, 3 cookies, 4 title, 5 html

    ninja::Context ctx;
    ctx.url = sections[0];
    ctx.final_url = sections[1];
    ctx.title = sections[4];
    ctx.html = sections[5];

    // parse headers section (Key: Value lines)
    {
        std::istringstream iss(sections[2]);
        std::string line;
        while (std::getline(iss, line)) {
            if (line.empty()) continue;
            auto pos = line.find(':');
            if (pos == std::string::npos) continue;
            std::string k = line.substr(0, pos);
            std::string v = line.substr(pos + 1);
            // trim leading space
            while (!v.empty() && (v.front() == ' ' || v.front() == '\t')) v.erase(v.begin());
            ctx.headers[k] = v;
        }
    }
    // parse cookies section (k=v lines)
    {
        std::istringstream iss(sections[3]);
        std::string line;
        while (std::getline(iss, line)) {
            if (line.empty()) continue;
            auto pos = line.find('=');
            if (pos == std::string::npos) continue;
            ctx.cookies[line.substr(0, pos)] = line.substr(pos + 1);
        }
    }

    ninja::DetectorRegistry reg;
    reg.add(std::make_unique<ninja::TechDetector>());
    reg.add(std::make_unique<ninja::LanguageDetector>());
    reg.add(std::make_unique<ninja::DatabaseDetector>());
    reg.add(std::make_unique<ninja::ContentLanguageDetector>());
    reg.add(std::make_unique<ninja::SocialDetector>());
    reg.add(std::make_unique<ninja::ContactDetector>());
    reg.add(std::make_unique<ninja::SqlErrorDetector>());

    auto results = reg.runAll(ctx);

    // technologies
    std::cout << "{";
    // programming_languages
    std::cout << "\"programming_languages\":[";
    bool first = true;
    for (const auto& f : results["programming_languages"]) {
        if (!first) std::cout << ",";
        std::cout << "\"" << jsonEscape(f.name) << "\"";
        first = false;
    }
    std::cout << "],";

    // technologies
    std::cout << "\"technologies\":[";
    first = true;
    for (const auto& f : results["technologies"]) {
        if (!first) std::cout << ",";
        std::cout << "{\"name\":\"" << jsonEscape(f.name) << "\",\"category\":\"" << jsonEscape(f.category) << "\",\"confidence\":" << f.confidence << "}";
        first = false;
    }
    std::cout << "],";

    // databases
    std::cout << "\"databases\":[";
    first = true;
    for (const auto& f : results["databases"]) {
        if (!first) std::cout << ",";
        std::cout << "{\"name\":\"" << jsonEscape(f.name) << "\",\"note\":\"" << jsonEscape(f.evidence) << "\",\"confidence\":" << f.confidence << "}";
        first = false;
    }
    std::cout << "],";

    // content_language
    std::string cl = "unknown";
    if (!results["content_language"].empty()) cl = results["content_language"][0].name;
    std::cout << "\"content_language\":\"" << jsonEscape(cl) << "\",";

    // social_links
    std::cout << "\"social_links\":{";
    first = true;
    for (const auto& f : results["social_links"]) {
        if (!first) std::cout << ",";
        std::cout << "\"" << jsonEscape(f.name) << "\":\"" << jsonEscape(f.evidence) << "\"";
        first = false;
    }
    std::cout << "},";

    // emails & phones
    std::cout << "\"emails\":[";
    first = true;
    for (const auto& f : results["contacts"]) {
        if (f.category != "Email") continue;
        if (!first) std::cout << ",";
        std::cout << "\"" << jsonEscape(f.name) << "\"";
        first = false;
    }
    std::cout << "],";
    std::cout << "\"phones\":[";
    first = true;
    for (const auto& f : results["contacts"]) {
        if (f.category != "Phone") continue;
        if (!first) std::cout << ",";
        std::cout << "\"" << jsonEscape(f.name) << "\"";
        first = false;
    }
    std::cout << "]";

    // sql errors / injection hints
    std::cout << ",\"sql_errors\":[";
    first = true;
    if (results.count("sql_error")) {
        for (const auto& f : results.at("sql_error")) {
            if (f.category != "sql_errors") continue;
            if (!first) std::cout << ",";
            std::cout << "{\"name\":\"" << jsonEscape(f.name) << "\",\"evidence\":\"" << jsonEscape(f.evidence) << "\",\"confidence\":" << f.confidence << "}";
            first = false;
        }
    }
    std::cout << "],";
    std::cout << "\"sql_injection\":[";
    first = true;
    if (results.count("sql_error")) {
        for (const auto& f : results.at("sql_error")) {
            if (f.category != "sql_injection") continue;
            if (!first) std::cout << ",";
            std::cout << "{\"name\":\"" << jsonEscape(f.name) << "\",\"evidence\":\"" << jsonEscape(f.evidence) << "\",\"confidence\":" << f.confidence << "}";
            first = false;
        }
    }
    std::cout << "]";

    std::cout << "}\n";
    return 0;
}

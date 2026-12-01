#include "detectors/language_detector.hpp"
#include "detectors/tech_detector.hpp"
#include "json_escape.hpp"
#include <set>
#include <string>

namespace ninja {

namespace {
std::set<std::string> techNames(const Context& ctx) {
    TechDetector td;
    auto techs = td.detect(ctx);
    std::set<std::string> names;
    for (const auto& f : techs) names.insert(f.name);
    return names;
}
}

std::vector<Finding> LanguageDetector::detect(const Context& ctx) const {
    std::set<std::string> techs = techNames(ctx);
    std::string haystack;
    haystack += ctx.url + "\n" + ctx.final_url + "\n";
    for (const auto& kv : ctx.headers) haystack += kv.first + ": " + kv.second + "\n";
    for (const auto& kv : ctx.cookies) haystack += kv.first + "=" + kv.second + "\n";
    haystack += ctx.title + "\n";
    std::string signals = extractSignals(ctx.html);
    haystack += (signals.size() > 200000 ? signals.substr(0, 200000) : signals);

    std::string powered, server;
    for (const auto& kv : ctx.headers) {
        std::string k = toLower(kv.first);
        if (k == "x-powered-by") powered = kv.second;
        if (k == "server") server = kv.second;
    }
    std::string poweredL = toLower(powered);
    std::string serverL = toLower(server);
    std::string cookieL;
    for (const auto& kv : ctx.cookies) cookieL += toLower(kv.first) + "=" + toLower(kv.second) + ";";
    std::string urlL = toLower(ctx.url + " " + ctx.final_url);
    std::string htmlL = toLower(ctx.html);

    std::vector<Finding> out;
    auto add = [&](const std::string& name, double conf = 0.85) {
        for (const auto& f : out) if (f.name == name) return;
        out.push_back({name, "Programming Language", conf, ""});
    };

    if (poweredL.find("php") != std::string::npos || htmlL.find("php") != std::string::npos ||
        urlL.find(".php") != std::string::npos || cookieL.find("phpsessid") != std::string::npos) {
        add("PHP");
    }
    if (poweredL.find("express") != std::string::npos || cookieL.find("connect.sid") != std::string::npos) {
        add("Node.js / JavaScript (Express)");
    }
    if (poweredL.find("asp.net") != std::string::npos || htmlL.find("__viewstate") != std::string::npos ||
        urlL.find(".aspx") != std::string::npos || cookieL.find("asp.net_sessionid") != std::string::npos) {
        add("C# / .NET (ASP.NET)");
    }
    if (techs.count("Django")) add("Python (Django)");
    if (techs.count("Flask")) add("Python (Flask)");
    if (techs.count("FastAPI")) add("Python (FastAPI)");
    if (techs.count("Laravel")) add("PHP (Laravel)");
    if (techs.count("Ruby on Rails")) add("Ruby (Rails)");
    if (techs.count("Spring")) add("Java (Spring)");
    if (cookieL.find("jsessionid") != std::string::npos || urlL.find(".jsp") != std::string::npos || urlL.find(".do") != std::string::npos) {
        add("Java");
    }
    if (serverL.find("gunicorn") != std::string::npos || serverL.find("uvicorn") != std::string::npos) {
        add("Python");
    }
    if (serverL.find("passenger") != std::string::npos || serverL.find("phusion") != std::string::npos) {
        add("Ruby");
    }
    if (techs.count("Next.js") || techs.count("Nuxt.js") || techs.count("React") ||
        techs.count("Vue.js") || techs.count("Angular") || techs.count("Svelte")) {
        add("JavaScript/TypeScript (frontend)");
    }
    if (htmlL.find("perl") != std::string::npos || urlL.find(".pl") != std::string::npos) {
        add("Perl");
    }
    if (serverL.find("go") != std::string::npos && (htmlL.find("golang") != std::string::npos || htmlL.find("gin") != std::string::npos)) {
        add("Go");
    }
    return out;
}

} // namespace ninja

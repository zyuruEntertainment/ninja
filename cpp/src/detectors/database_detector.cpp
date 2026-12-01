#include "detectors/database_detector.hpp"
#include "detectors/tech_detector.hpp"
#include "json_escape.hpp"
#include <map>
#include <set>
#include <string>
#include <vector>

namespace ninja {

namespace {
std::set<std::string> techNames(const Context& ctx) {
    TechDetector td;
    auto techs = td.detect(ctx);
    std::set<std::string> names;
    for (const auto& f : techs) names.insert(f.name);
    return names;
}

struct DefaultDb { std::string db; std::string note; };
}

std::vector<Finding> DatabaseDetector::detect(const Context& ctx) const {
    std::set<std::string> techs = techNames(ctx);

    std::string haystack;
    haystack += ctx.url + "\n" + ctx.final_url + "\n";
    for (const auto& kv : ctx.headers) haystack += kv.first + ": " + kv.second + "\n";
    for (const auto& kv : ctx.cookies) haystack += kv.first + "=" + kv.second + "\n";
    haystack += ctx.title + "\n";
    std::string signals = extractSignals(ctx.html);
    if (signals.size() > 200000) haystack += signals.substr(0, 200000);
    else haystack += signals;
    std::string low = toLower(haystack);

    std::map<std::string, std::pair<std::string, double>> db; // name -> {note, conf}

    auto add = [&](const std::string& name, const std::string& note, double conf = 0.7) {
        if (db.find(name) == db.end()) db[name] = {note, conf};
    };

    // explicit mentions
    struct Exp { std::string name; std::vector<std::string> needles; };
    std::vector<Exp> exps = {
        {"MySQL", {"mysql", "phpmyadmin"}},
        {"PostgreSQL", {"postgres", "postgresql"}},
        {"MongoDB", {"mongodb", "mongoose"}},
        {"Redis", {"redis"}},
        {"SQLite", {"sqlite"}},
        {"MariaDB", {"mariadb"}},
        {"Oracle DB", {"ora-", "oracle database", "oracle.jdbc", "oracle.sql"}},
        {"SQL Server", {"sql server", "mssql", "sqlsrv"}},
        {"Elasticsearch", {"elasticsearch", "elastic"}},
        {"Firebase", {"firebase", "firebaseio"}},
        {"Supabase", {"supabase"}},
        {"DynamoDB", {"dynamodb"}},
    };
    for (const auto& e : exps) {
        for (const auto& n : e.needles) {
            if (low.find(n) != std::string::npos) {
                add(e.name, "Explicitly mentioned in page/headers");
                break;
            }
        }
    }

    // framework defaults
    std::map<std::string, DefaultDb> defaults = {
        {"WordPress", {"MySQL", "WordPress conventionally uses MySQL/MariaDB"}},
        {"Laravel", {"MySQL/PostgreSQL", "Common Laravel default; verify via config"}},
        {"Django", {"PostgreSQL/SQLite", "Django default SQLite in dev, PostgreSQL in prod"}},
        {"Ruby on Rails", {"PostgreSQL/MySQL", "Rails commonly uses PostgreSQL or MySQL"}},
        {"Drupal", {"MySQL/PostgreSQL", "Drupal supports MySQL/PostgreSQL/SQLite"}},
        {"Magento", {"MySQL", "Magento uses MySQL/MariaDB"}},
        {"Joomla", {"MySQL", "Joomla uses MySQL/MariaDB"}},
        {"Express", {"MongoDB/PostgreSQL", "Express apps often use MongoDB or PostgreSQL"}},
        {"ASP.NET", {"SQL Server", "ASP.NET commonly uses SQL Server"}},
        {"Spring", {"PostgreSQL/MySQL", "Spring Boot commonly uses PostgreSQL/MySQL"}},
        {"Flask", {"SQLite/PostgreSQL", "Flask often uses SQLite or PostgreSQL"}},
        {"FastAPI", {"PostgreSQL", "FastAPI commonly uses PostgreSQL"}},
        {"Symfony", {"MySQL/PostgreSQL", "Symfony commonly uses MySQL/PostgreSQL"}},
        {"CodeIgniter", {"MySQL", "CodeIgniter commonly uses MySQL"}},
        {"CakePHP", {"MySQL", "CakePHP commonly uses MySQL"}},
        {"Firebase", {"Firestore/Realtime DB", "Firebase backend-as-a-service"}},
        {"Supabase", {"PostgreSQL", "Supabase is PostgreSQL-based"}},
    };
    for (const auto& tech : techs) {
        auto it = defaults.find(tech);
        if (it != defaults.end()) {
            add(it->second.db, "Inferred from " + tech + ": " + it->second.note, 0.6);
        }
    }

    // cookie/url hints
    if (low.find("phpmyadmin") != std::string::npos) add("MySQL", "phpMyAdmin reference");
    if (low.find("adminer") != std::string::npos) add("MySQL/PostgreSQL", "Adminer reference");
    if (low.find("firebase") != std::string::npos) add("Firestore/Realtime DB", "Firebase reference");
    if (low.find("supabase") != std::string::npos) add("PostgreSQL", "Supabase reference");

    std::vector<Finding> out;
    for (const auto& kv : db) {
        out.push_back({kv.first, "Database", kv.second.second, kv.second.first});
    }
    return out;
}

} // namespace ninja

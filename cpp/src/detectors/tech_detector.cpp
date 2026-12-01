#include "detectors/tech_detector.hpp"
#include "json_escape.hpp"
#include <algorithm>
#include <string>
#include <vector>

namespace ninja {

namespace {
struct Sig {
    std::string name;
    std::string category;
    std::vector<std::string> needles;
};

const std::vector<Sig> SIGS = {
    // CMS
    {"WordPress", "CMS", {"wp-content", "wp-includes", "wp-json", "wordpress", "/wp-admin", "wp-emoji"}},
    {"Drupal", "CMS", {"drupal", "sites/default/files", "misc/drupal", "x-drupal-cache"}},
    {"Joomla", "CMS", {"joomla", "/components/com_", "Joomla!"}},
    {"Magento", "CMS/E-commerce", {"magento", "skin/frontend", "js/mage"}},
    {"Shopify", "E-commerce", {"cdn.shopify.com", "shopify", "myshopify.com"}},
    {"Wix", "Website Builder", {"wix.com", "wixstatic", "_wix", "X-Wix"}},
    {"Squarespace", "Website Builder", {"squarespace", "sqsp"}},
    {"Webflow", "Website Builder", {"webflow", "assets.website-files.com"}},
    {"Ghost", "CMS", {"ghost-url", "ghost.io", "ghost.org"}},
    {"TYPO3", "CMS", {"typo3", "TYPO3"}},
    {"PrestaShop", "E-commerce", {"prestashop", "presta"}},
    {"OpenCart", "E-commerce", {"opencart", "catalog/view/theme"}},
    {"Umbraco", "CMS", {"umbraco"}},
    {"Kentico", "CMS", {"kentico"}},
    {"Sitecore", "CMS", {"sitecore"}},
    {"HubSpot", "CMS/Marketing", {"hubspot", "hs-scripts", "hsforms"}},
    {"Strapi", "Headless CMS", {"strapi"}},
    {"Contentful", "Headless CMS", {"contentful.com", "contentful "}},
    // Frameworks backend
    {"Laravel", "Framework", {"laravel", "laravel_session", "XSRF-TOKEN", "laravel-echo"}},
    {"Django", "Framework", {"django", "csrftoken"}},
    {"Ruby on Rails", "Framework", {"rails", "_rails", "actionpack", "authenticity_token"}},
    {"Express", "Framework", {"express", "connect.sid"}},
    {"ASP.NET", "Framework", {"asp.net", "__viewstate", "aspnet", "X-AspNet-Version", ".aspx"}},
    {"Spring", "Framework", {"spring", "jsessionid", "springframework"}},
    {"Flask", "Framework", {"flask", "werkzeug"}},
    {"FastAPI", "Framework", {"fastapi"}},
    {"Symfony", "Framework", {"symfony"}},
    {"CodeIgniter", "Framework", {"codeigniter", "ci_session"}},
    {"CakePHP", "Framework", {"cakephp"}},
    {"Yii", "Framework", {"yii.js", "yii.min.js", "YII_", "yii/framework"}},
    {"Zend Framework", "Framework", {"zend"}},
    // Frontend
    {"React", "Frontend", {"react-dom", "react.production", "data-reactroot", "__react"}},
    {"Next.js", "Framework/SSR", {"__NEXT_DATA__", "_next/static", "next/dist", "next/router"}},
    {"Vue.js", "Frontend", {"vue.js", "vue.min.js", "__vue__", "v-cloak", "data-v-"}},
    {"Nuxt.js", "Framework/SSR", {"nuxt", "__NUXT__", "_nuxt"}},
    {"Angular", "Frontend", {"angular.js", "angular.min.js", "ng-version", "ng-app", "zone.js"}},
    {"Svelte", "Frontend", {"svelte.js", "svelte.min.js", "__svelte", "svelte-"}},
    {"Ember.js", "Frontend", {"ember.js", "ember.min.js", "Ember.Application"}},
    {"Backbone.js", "Frontend", {"backbone"}},
    {"jQuery", "Library", {"jquery"}},
    {"Bootstrap", "CSS Framework", {"bootstrap"}},
    {"Tailwind CSS", "CSS Framework", {"tailwindcss", "tailwind.css", "tailwind.min.css"}},
    {"Foundation", "CSS Framework", {"foundation.min.css", "foundation.js", "foundation.min.js"}},
    {"Bulma", "CSS Framework", {"bulma"}},
    {"Materialize", "CSS Framework", {"materialize"}},
    {"Semantic UI", "CSS Framework", {"semantic"}},
    // Servers
    {"Nginx", "Web Server", {"nginx"}},
    {"Apache", "Web Server", {"apache"}},
    {"IIS", "Web Server", {"microsoft-iis", "IIS/"}},
    {"LiteSpeed", "Web Server", {"litespeed"}},
    {"Caddy", "Web Server", {"caddy"}},
    {"Tomcat", "App Server", {"tomcat", "coyote"}},
    {"Gunicorn", "App Server", {"gunicorn"}},
    {"Uvicorn", "App Server", {"uvicorn"}},
    {"Kestrel", "App Server", {"kestrel"}},
    // CDN/Hosting
    {"Cloudflare", "CDN/Security", {"cloudflare", "cf-ray", "__cfduid", "cf-cache-status"}},
    {"AWS CloudFront", "CDN", {"cloudfront", "X-Amz-Cf"}},
    {"Fastly", "CDN", {"fastly", "X-Fastly"}},
    {"Akamai", "CDN", {"akamai", "X-Akamai"}},
    {"Vercel", "Hosting", {"vercel", "x-vercel", ".vercel.app"}},
    {"Netlify", "Hosting", {"netlify", "x-nf-"}},
    {"GitHub Pages", "Hosting", {"github.io", "github pages"}},
    {"Heroku", "Hosting", {"heroku"}},
    {"Google Cloud", "Cloud", {"google cloud", "gcp", "googleapis"}},
    {"Azure", "Cloud", {"X-Azure", "azurewebsites", "azureedge", "azurefd.net"}},
    {"DigitalOcean", "Cloud", {"digitalocean"}},
    // Analytics
    {"Google Analytics", "Analytics", {"google-analytics", "googletagmanager", "gtag(", "ga.js"}},
    {"Google Tag Manager", "Analytics", {"googletagmanager.com/gtm"}},
    {"Facebook Pixel", "Analytics", {"fbevents", "fbq("}},
    {"Hotjar", "Analytics", {"hotjar"}},
    {"Mixpanel", "Analytics", {"mixpanel"}},
    {"Segment", "Analytics", {"segment.com", "analytics.js"}},
    {"Plausible", "Analytics", {"plausible"}},
    {"Matomo", "Analytics", {"matomo", "piwik"}},
    {"Microsoft Clarity", "Analytics", {"clarity.ms"}},
    // Security
    {"reCAPTCHA", "Security", {"recaptcha", "g-recaptcha"}},
    {"hCaptcha", "Security", {"hcaptcha"}},
    {"Cloudflare Turnstile", "Security", {"turnstile", "cf-turnstile"}},
    // Database explicit
    {"MySQL", "Database", {"mysql", "phpmyadmin"}},
    {"PostgreSQL", "Database", {"postgres", "postgresql"}},
    {"MongoDB", "Database", {"mongodb", "mongoose"}},
    {"Redis", "Database", {"redis"}},
    {"SQLite", "Database", {"sqlite"}},
    {"MariaDB", "Database", {"mariadb"}},
    {"Oracle DB", "Database", {"ora-", "oracle database", "oracle.jdbc", "oracle.sql"}},
    {"SQL Server", "Database", {"sql server", "mssql", "sqlsrv"}},
    {"Elasticsearch", "Database/Search", {"elasticsearch", "elastic"}},
    {"Firebase", "BaaS", {"firebase", "firebaseio"}},
    {"Supabase", "BaaS", {"supabase"}},
    {"DynamoDB", "Database", {"dynamodb"}},
};
}

std::vector<Finding> TechDetector::detect(const Context& ctx) const {
    std::string headerHaystack;
    headerHaystack += ctx.url + "\n" + ctx.final_url + "\n";
    for (const auto& kv : ctx.headers) headerHaystack += kv.first + ": " + kv.second + "\n";
    for (const auto& kv : ctx.cookies) headerHaystack += kv.first + "=" + kv.second + "\n";
    headerHaystack += ctx.title + "\n";

    std::string signalHaystack = extractSignals(ctx.html);

    std::vector<Finding> out;
    for (const auto& sig : SIGS) {
        bool cloudish = sig.category.find("Cloud") != std::string::npos ||
                       sig.category.find("CDN") != std::string::npos ||
                       sig.category.find("Hosting") != std::string::npos;
        for (const auto& needle : sig.needles) {
            bool inHeader = containsIgnoreCase(headerHaystack, needle);
            bool inSignal = !cloudish && containsIgnoreCase(signalHaystack, needle);
            if (inHeader || inSignal) {
                double conf = inHeader ? 1.0 : 0.8;
                out.push_back({sig.name, sig.category, conf, "matched: " + needle});
                break;
            }
        }
    }
    return out;
}

} // namespace ninja

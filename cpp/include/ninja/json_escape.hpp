#pragma once
#include <string>

std::string jsonEscape(const std::string& input);
std::string toLower(std::string s);
bool containsIgnoreCase(const std::string& haystack, const std::string& needle);
std::string extractSignals(const std::string& html);

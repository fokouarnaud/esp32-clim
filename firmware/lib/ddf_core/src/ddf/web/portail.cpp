#include "ddf/web/portail.h"

#include <cctype>

#include "ddf/web/reseau.h"

namespace ddf {

namespace {

// Chemins par lesquels Android, iOS/macOS, Windows et Firefox testent l'accès à internet.
const char* const SONDES[] = {
    "/generate_204", "/gen_204",                       // Android, Chrome
    "/hotspot-detect.html", "/library/test/success.html",  // Apple
    "/connecttest.txt", "/ncsi.txt", "/redirect",      // Windows
    "/success.txt", "/canonical.html",                 // Firefox
};

std::string sansPortEnMinuscules(const std::string& hote) {
  std::string h;
  for (char c : hote) {
    if (c == ':') break;
    h.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(c))));
  }
  return h;
}

bool estAdresseIpv4(const std::string& h) {
  if (h.empty()) return false;
  int points = 0;
  for (char c : h) {
    if (c == '.') ++points;
    else if (!std::isdigit(static_cast<unsigned char>(c))) return false;
  }
  return points == 3;
}

}  // namespace

std::string redirectionPortail(const std::string& hote, const std::string& chemin) {
  const std::string page = std::string("http://") + IP_AP + "/";
  for (const char* s : SONDES)
    if (chemin == s) return page;
  const std::string h = sansPortEnMinuscules(hote);
  if (h.empty() || estAdresseIpv4(h)) return "";
  if (h == NOM_MDNS || h == std::string(NOM_MDNS) + ".local") return "";
  return page;
}

}  // namespace ddf

// Configuration réseau locale — US-E1 (AGENTS.md, PRD-3) et NF5 (AP WPA2).
// Les mots de passe réels viennent de secrets.h (ignoré par git) ou de la NVS, jamais du dépôt.
#pragma once

#include <string>

namespace ddf {

constexpr const char* SSID_AP = "CF-DDF";
constexpr const char* NOM_MDNS = "cf-ddf";  // http://cf-ddf.local
constexpr const char* IP_AP = "192.168.4.1";

struct ConfigReseau {
  std::string motDePasseAp;  // WPA2 : 8 à 63 caractères
  std::string ssidSite;      // vide : AP seul (pas de STA)
  std::string motDePasseSite;
};

enum class ErreurReseau : unsigned char {
  AUCUNE, MDP_AP_TROP_COURT, MDP_AP_TROP_LONG, MDP_SITE_INVALIDE
};

ErreurReseau validerConfigReseau(const ConfigReseau& c);

// Le STA n'est activé que si un réseau de site est configuré ; l'AP l'est toujours.
bool staActive(const ConfigReseau& c);

// Reconnexion STA : délai d'attente croissant (5 s, 10 s, 20 s … plafonné à 300 s).
long delaiReconnexionS(int tentative);

}  // namespace ddf

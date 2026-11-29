#include "ddf/web/reseau.h"

namespace ddf {

namespace {
constexpr std::size_t MDP_WPA2_MIN = 8;
constexpr std::size_t MDP_WPA2_MAX = 63;
constexpr long DELAI_INITIAL_S = 5;
constexpr long DELAI_MAX_S = 300;
}  // namespace

ErreurReseau validerConfigReseau(const ConfigReseau& c) {
  if (c.motDePasseAp.size() < MDP_WPA2_MIN) return ErreurReseau::MDP_AP_TROP_COURT;
  if (c.motDePasseAp.size() > MDP_WPA2_MAX) return ErreurReseau::MDP_AP_TROP_LONG;
  // Réseau de site ouvert (mot de passe vide) admis ; sinon règles WPA2.
  if (!c.ssidSite.empty() && !c.motDePasseSite.empty() &&
      (c.motDePasseSite.size() < MDP_WPA2_MIN || c.motDePasseSite.size() > MDP_WPA2_MAX))
    return ErreurReseau::MDP_SITE_INVALIDE;
  return ErreurReseau::AUCUNE;
}

bool staActive(const ConfigReseau& c) { return !c.ssidSite.empty(); }

long delaiReconnexionS(int tentative) {
  long d = DELAI_INITIAL_S;
  for (int i = 0; i < tentative && d < DELAI_MAX_S; ++i) d *= 2;
  return d < DELAI_MAX_S ? d : DELAI_MAX_S;
}

}  // namespace ddf

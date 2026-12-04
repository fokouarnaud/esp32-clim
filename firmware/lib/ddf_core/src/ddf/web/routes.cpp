#include "ddf/web/routes.h"

#include <cctype>
#include <cstring>

namespace ddf {

namespace {

const Route ROUTES[] = {
    {Methode::GET, "/", ActionWeb::LIRE},
    {Methode::GET, "/api/etat", ActionWeb::LIRE},
    {Methode::GET, "/api/alarmes", ActionWeb::LIRE},
    {Methode::GET, "/api/export", ActionWeb::LIRE},
    {Methode::GET, "/api/depannage", ActionWeb::LIRE},
    {Methode::POST, "/api/login", ActionWeb::LIRE},
    {Methode::POST, "/api/parametres", ActionWeb::MODIFIER_PARAMETRE},
    {Methode::POST, "/api/etiquette", ActionWeb::ETIQUETER},
    {Methode::POST, "/api/bypass", ActionWeb::BYPASS},
    {Methode::POST, "/api/apprentissage", ActionWeb::APPRENTISSAGE},
    {Methode::POST, "/api/etalonnage", ActionWeb::ETALONNER},
    {Methode::POST, "/api/acquitter", ActionWeb::ACQUITTER},
    {Methode::POST, "/api/contacts", ActionWeb::GERER_CONTACTS},
    {Methode::POST, "/api/rearmer", ActionWeb::REARMER},
};

}  // namespace

const Route* trouverRoute(Methode m, const std::string& chemin, bool* methodeConnue) {
  if (methodeConnue != nullptr) *methodeConnue = false;
  for (const Route& r : ROUTES) {
    if (chemin != r.chemin) continue;
    if (r.methode == m) return &r;
    if (methodeConnue != nullptr) *methodeConnue = true;
  }
  return nullptr;
}

int controlerAcces(Methode m, const std::string& chemin, bool sessionValide, Role role) {
  bool methodeConnue = false;
  const Route* r = trouverRoute(m, chemin, &methodeConnue);
  if (r == nullptr) return methodeConnue ? 405 : 404;
  return codeHttp(sessionValide, role, r->action);
}

bool lireEntierRequete(const std::string& requete, const char* nom, long& valeur) {
  const std::string cle = std::string(nom) + "=";
  std::size_t pos = 0;
  while (pos < requete.size()) {
    std::size_t fin = requete.find('&', pos);
    if (fin == std::string::npos) fin = requete.size();
    if (requete.compare(pos, cle.size(), cle) == 0) {
      const std::string v = requete.substr(pos + cle.size(), fin - pos - cle.size());
      if (v.empty()) return false;
      long n = 0;
      for (char c : v) {
        if (!std::isdigit(static_cast<unsigned char>(c))) return false;
        n = n * 10 + (c - '0');
      }
      valeur = n;
      return true;
    }
    pos = fin + 1;
  }
  return false;
}

bool DiffuseurWebSocket::doitDiffuser(long tMs, bool changementEtat) {
  if (premier_ || changementEtat || tMs - dernier_ >= intervalleMs_) {
    premier_ = false;
    dernier_ = tMs;
    return true;
  }
  return false;
}

}  // namespace ddf

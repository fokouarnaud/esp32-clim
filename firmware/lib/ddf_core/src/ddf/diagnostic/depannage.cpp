#include "ddf/diagnostic/depannage.h"

#include <cctype>

namespace ddf {

namespace {

const char* const LIBELLES[NB_GRANDEURS] = {
    "BP (Tsat evaporation)",
    "HP (Tsat condensation)",
    "Surchauffe (T aspiration - Tsat BP)",
    "Sous-refroidissement (Tsat HP - T liquide)",
    "Approche condenseur (Tsat HP - T air)",
    "Ecart refoulement (T refoulement - Tsat HP)",
    "Courant compresseur",
    "Courant ventilateur evaporateur",
    "Temperature enceinte",
    "Tension secteur",
};

const char* const OUTILS[NB_GRANDEURS] = {
    "manifold BP",
    "manifold HP",
    "manifold BP + thermometre de contact",
    "manifold HP + thermometre de contact",
    "manifold HP + thermometre d'air",
    "manifold HP + thermometre de contact",
    "pince amperemetrique",
    "pince amperemetrique",
    "thermometre d'ambiance",
    "voltmetre",
};

std::string nettoyer(std::string s) {
  while (!s.empty() && (s.front() == ' ')) s.erase(s.begin());
  while (!s.empty() && (s.back() == ' ' || s.back() == '.')) s.pop_back();
  if (!s.empty()) s[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(s[0])));
  return s;
}

// Découpe le texte d'action du catalogue en étapes (séparateurs ',' et '.').
std::vector<std::string> etapes(const char* action) {
  std::vector<std::string> v;
  std::string courant;
  for (const char* p = action; *p != '\0'; ++p) {
    if (*p == ',' || *p == '.') {
      const std::string e = nettoyer(courant);
      if (e.size() > 3) v.push_back(e);
      courant.clear();
    } else {
      courant.push_back(*p);
    }
  }
  const std::string e = nettoyer(courant);
  if (e.size() > 3) v.push_back(e);
  return v;
}

}  // namespace

const char* libelleGrandeur(Grandeur g) {
  const std::size_t i = static_cast<std::size_t>(g);
  return i < NB_GRANDEURS ? LIBELLES[i] : "?";
}

const char* outilGrandeur(Grandeur g) {
  const std::size_t i = static_cast<std::size_t>(g);
  return i < NB_GRANDEURS ? OUTILS[i] : "?";
}

std::vector<MesureAControler> mesuresAControler(CodeDefaut d) {
  std::vector<MesureAControler> v;
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) {
    const Grandeur g = static_cast<Grandeur>(i);
    const Tendance t = tendanceAttendue(d, g);
    if (t != Tendance::INDIFFERENT) v.push_back({g, t, LIBELLES[i], OUTILS[i]});
  }
  return v;
}

FicheDepannage ficheDepannage(CodeDefaut d) {
  FicheDepannage f;
  const Defaut* def = catalogueDefaut(d);
  if (def == nullptr) return f;
  f.titre = std::string(def->codeTexte) + " - " + def->libelle;
  f.causes = def->causes;
  f.consequences = def->consequences;
  f.etapes = etapes(def->actionDepannage);
  f.mesures = mesuresAControler(d);
  return f;
}

}  // namespace ddf

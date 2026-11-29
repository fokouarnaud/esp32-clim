#include "ddf/modele/persistance.h"

#include <cmath>

namespace ddf {

namespace {

std::string cleGain(std::size_t i) { return std::string("g_") + codeVoieTexte(static_cast<CodeVoie>(i)); }
std::string cleOffset(std::size_t i) { return std::string("o_") + codeVoieTexte(static_cast<CodeVoie>(i)); }

}  // namespace

bool StockageMemoire::ecrireFloat(const std::string& cle, float valeur) {
  if (cle.empty() || cle.size() > LONGUEUR_CLE_NVS_MAX) return false;
  valeurs_[cle] = valeur;
  return true;
}

bool StockageMemoire::lireFloat(const std::string& cle, float& valeur) const {
  const auto it = valeurs_.find(cle);
  if (it == valeurs_.end()) return false;
  valeur = it->second;
  return true;
}

std::string cleNvs(const char* cleLongue) {
  std::string c = cleLongue;
  if (c.size() > LONGUEUR_CLE_NVS_MAX) c.resize(LONGUEUR_CLE_NVS_MAX);
  return c;
}

void sauvegarderEtalonnage(Stockage& s, const Voie voies[NB_VOIES]) {
  for (std::size_t i = 0; i < NB_VOIES; ++i) {
    s.ecrireFloat(cleGain(i), voies[i].gain);
    s.ecrireFloat(cleOffset(i), voies[i].offset);
  }
}

int chargerEtalonnage(const Stockage& s, Voie voies[NB_VOIES]) {
  int charges = 0;
  for (std::size_t i = 0; i < NB_VOIES; ++i) {
    float g = 0.0f, o = 0.0f;
    if (!s.lireFloat(cleGain(i), g) || !s.lireFloat(cleOffset(i), o)) continue;
    if (!std::isfinite(g) || !std::isfinite(o) || g <= 0.0f) continue;
    voies[i].gain = g;
    voies[i].offset = o;
    ++charges;
  }
  return charges;
}

void sauvegarderParametres(Stockage& s, const TableParametres& t) {
  for (std::size_t i = 0; i < t.taille(); ++i)
    s.ecrireFloat(cleNvs(t.parametre(i).cle), t.parametre(i).valeur);
}

int chargerParametres(const Stockage& s, TableParametres& t) {
  int charges = 0;
  for (std::size_t i = 0; i < t.taille(); ++i) {
    const char* cle = t.parametre(i).cle;
    float v = 0.0f;
    if (s.lireFloat(cleNvs(cle), v) && t.modifier(cle, v)) ++charges;
  }
  return charges;
}

}  // namespace ddf

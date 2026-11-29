// Persistance de la configuration (NVS) — US-A3 (étalonnage), US-B4 (paramètres).
// Le coeur ne connaît qu'une interface clé/valeur : la HAL `real` l'implémente avec
// Preferences (NVS ESP32), les tests et l'env `sim` avec StockageMemoire.
#pragma once

#include <map>
#include <string>

#include "ddf/modele/modele.h"
#include "ddf/modele/parametres.h"

namespace ddf {

constexpr std::size_t LONGUEUR_CLE_NVS_MAX = 15;  // limite de la NVS ESP-IDF

class Stockage {
 public:
  virtual ~Stockage() = default;
  virtual bool ecrireFloat(const std::string& cle, float valeur) = 0;
  virtual bool lireFloat(const std::string& cle, float& valeur) const = 0;
};

class StockageMemoire : public Stockage {
 public:
  bool ecrireFloat(const std::string& cle, float valeur) override;
  bool lireFloat(const std::string& cle, float& valeur) const override;
  std::size_t taille() const { return valeurs_.size(); }

 private:
  std::map<std::string, float> valeurs_;
};

// Clé NVS dérivée (<= 15 caractères).
std::string cleNvs(const char* cleLongue);

// Étalonnage : clés "g_<VOIE>" et "o_<VOIE>".
void sauvegarderEtalonnage(Stockage& s, const Voie voies[NB_VOIES]);
// Charge les coefficients présents et plausibles (finis, gain > 0) ; retourne le nombre de voies chargées.
int chargerEtalonnage(const Stockage& s, Voie voies[NB_VOIES]);

void sauvegarderParametres(Stockage& s, const TableParametres& t);
// Passe par TableParametres::modifier : une valeur hors bornes stockée est ignorée.
int chargerParametres(const Stockage& s, TableParametres& t);

}  // namespace ddf

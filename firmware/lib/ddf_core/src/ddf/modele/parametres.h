// Table des paramètres réglables depuis la page web (rôle admin) — US-B4.
// Entité Parametre (PRD-4) : chaque seuil a une clé, des bornes et une valeur par défaut.
#pragma once

#include <cstddef>

#include "ddf/alertes/alertes.h"
#include "ddf/diagnostic/diagnostic.h"
#include "ddf/modele/modele.h"
#include "ddf/surete/surete.h"

namespace ddf {

class TableParametres {
 public:
  TableParametres();  // valeurs par défaut = celles des structures Parametres*

  std::size_t taille() const;
  const Parametre* trouver(const char* cle) const;
  const Parametre& parametre(std::size_t i) const;  // 0 <= i < taille()

  // Refusé (false, rien modifié) si la clé est inconnue ou la valeur hors bornes.
  bool modifier(const char* cle, float valeur);
  void reinitialiser();

  ParametresDiagnostic diagnostic() const;
  ParametresSurete surete() const;
  ParametresAlertes alertes() const;

 private:
  float valeur(const char* cle) const;
  int indice(const char* cle) const;  // -1 si inconnue
  static constexpr std::size_t N = 14;
  Parametre p_[N];
};

}  // namespace ddf

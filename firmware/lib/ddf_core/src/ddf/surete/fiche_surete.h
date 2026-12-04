// Fiche des 3 coupures de sûreté (US-C1, US-D2, US-E2, US-H2) : ce qui a coupé, pourquoi et quoi
// faire. Source unique pour l'écran OLED, la page web et le tableau du rapport (gen_matrice.py).
// La fiche EXPLIQUE une coupure ; elle ne la commande jamais (seule GestionSurete commande le relais).
// Textes en ASCII : ils partent aussi sur l'OLED (accents rétablis à l'impression du rapport).
#pragma once

#include "ddf/surete/surete.h"

namespace ddf {

struct FicheSurete {
  CauseSurete cause;
  const char* code;           // HP_MAX, I_MAX, U_MIN (entité ActionSurete, PRD-4)
  const char* libelle;
  const char* declenchement;  // condition confirmée qui ouvre le relais
  const char* causes;
  const char* defautsLies;    // défauts F1..F10 à rechercher ensuite au diagnostic
  const char* action;
  const char* oled;           // ligne 3 de l'écran, après « COUPURE »
  const char* conseilOled;    // ligne 4 de l'écran (<= 21 caractères)
};

// nullptr pour CauseSurete::AUCUNE.
const FicheSurete* ficheSurete(CauseSurete cause);

}  // namespace ddf

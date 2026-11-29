// Sûreté : coupure du compresseur — US-C1, US-C2 (AGENTS.md, PRD-3).
// Seules 3 causes peuvent couper : HP excessive, surintensité, sous-tension sévère.
// Le diagnostic F1-F10 n'est PAS une entrée de ce module (par construction).
// Matériel : relais NF fail-safe -> ESP32 hors service = compresseur autorisé.
#pragma once

#include "ddf/modele/modele.h"

namespace ddf {

struct ParametresSurete {
  float hpMaxBar = 26.0f;          // bar relatif, sous le pressostat HP de sécurité
  float iMaxA = 8.0f;              // A, surintensité compresseur
  float uMinV = 180.0f;            // V, sous-tension sévère
  long confirmationS = 10;         // durée de persistance avant coupure
  long antiCourtCycleS = 300;      // délai minimal avant réautorisation
  int maxCoupuresParHeure = 3;     // au-delà : verrouillage, réarmement manuel
};

enum class CauseSurete : unsigned char { AUCUNE, HP_MAX, I_MAX, U_MIN };

// Entité ActionSurete (PRD-4) : état exposé au relais, au journal et à l'IHM.
struct EtatSurete {
  bool couperCompresseur;  // true = exciter le relais pour ouvrir le contact NF
  CauseSurete cause;
  bool verrouille;
  bool bypass;
};

class GestionSurete {
 public:
  explicit GestionSurete(const ParametresSurete& p = ParametresSurete());

  // Un appel par seconde. Une mesure invalide ne provoque jamais de coupure.
  EtatSurete evaluer(long t, const Mesure& pHp, const Mesure& iCmp, const Mesure& uSec,
                     bool bypassPhysique);

  void definirBypassWeb(bool actif);   // US-C2, rôle admin
  void reamorcerManuel();              // lève le verrouillage

 private:
  CauseSurete conditionActive(const Mesure& pHp, const Mesure& iCmp, const Mesure& uSec) const;

  ParametresSurete p_;
  bool bypassWeb_;
  CauseSurete conditionPrec_;
  long debutCondition_;
  bool coupe_;
  CauseSurete causeCoupure_;
  long instantCoupure_;
  bool verrouille_;
  long historique_[8];  // instants des dernières coupures
  int nbHistorique_;
};

}  // namespace ddf

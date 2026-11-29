// Signes de vie du système : retour secteur et bilan quotidien — US-D3 (AGENTS.md, PRD-3).
// La HAL mémorise régulièrement (RTC/NVS) l'instant de « dernière vie » ; au redémarrage,
// l'écart révèle la durée de la coupure secteur.
#pragma once

#include <string>

#include "ddf/modele/modele.h"

namespace ddf {

struct ParametresVie {
  long seuilCoupureS = 60;        // en dessous : simple redémarrage, pas de SMS
  bool bilanQuotidienActif = false;  // option (US-D3)
  int heureBilanLocale = 8;       // heure locale d'envoi du bilan
  long decalageUtcS = 3600;       // Cameroun : UTC+1, sans heure d'été
};

class SuiviSysteme {
 public:
  explicit SuiviSysteme(const ParametresVie& p = ParametresVie());

  // Au démarrage : durée de la coupure à signaler (0 si rien à signaler).
  long dureeCoupureASignaler(long maintenant, long derniereVie) const;

  // true une seule fois par jour local, à partir de l'heure du bilan, si l'option est active.
  bool bilanDu(long maintenant);

 private:
  ParametresVie p_;
  long dernierJourBilan_;
};

std::string formaterSmsRetourSecteur(const char* installation, long dureeCoupureS);
std::string formaterSmsBilan(const char* installation, const Mesure& tAmb, int nbAlarmes24h,
                             CodeDefaut defautActif);

}  // namespace ddf

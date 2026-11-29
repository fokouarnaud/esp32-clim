// Scénarios rejouables NORMAL + F1…F10 (entité Scenario, PRD-4) — US-G2.
// Utilisé par l'env PlatformIO `sim` (Velxio) à la place des capteurs, et par les
// tests de bout en bout du moteur DDF. Déterministe : même graine + même t = même échantillon.
#pragma once

#include "ddf/modele/modele.h"

namespace ddf {

struct ParametresScenario {
  long debutDefautS = 3600;  // apparition du défaut après le démarrage
  long rampeS = 300;         // installation progressive du défaut
  float courantNominalA = 3.0f;
};

// CodeDefaut::AUCUN désigne le scénario NORMAL.
const char* descriptionScenario(CodeDefaut scenario);

class GenerateurScenario {
 public:
  GenerateurScenario(CodeDefaut scenario, unsigned graine,
                     const ParametresScenario& p = ParametresScenario());

  // Échantillon brut (voies capteurs) à l'instant t (s), compresseur en marche continue.
  Echantillon echantillon(long t) const;
  float courantNominal() const { return p_.courantNominalA; }

 private:
  float bruit(long t, unsigned voie, float amplitude) const;

  CodeDefaut scenario_;
  unsigned graine_;
  ParametresScenario p_;
};

}  // namespace ddf

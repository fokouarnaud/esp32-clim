// Point d'entrée de l'env `sim` (US-G1, US-G2) : rejoue un scénario NORMAL/F1..F10 à travers
// le MÊME ControleurDdf que l'env `real`, accéléré (1 cycle de 10 s simulées toutes les 100 ms).
// Sortie : une ligne JSON par cycle sur le port série (tableau de bord / Velxio).
#include <Arduino.h>

#include "ddf/controleur.h"

using namespace ddf;

namespace {
const ParametresScenario kScenario;
SourceScenario source(GenerateurScenario(static_cast<CodeDefaut>(SCENARIO), 2024, kScenario));
ControleurDdf* controleur = nullptr;
long tSimule = 0;
}  // namespace

void setup() {
  Serial.begin(115200);
  static TableParametres parametres;
  static ControleurDdf c(source, parametres, kScenario.courantNominalA);
  controleur = &c;
  Serial.printf("CF-DDF sim : %s\n", descriptionScenario(static_cast<CodeDefaut>(SCENARIO)));
}

void loop() {
  const ResultatCycle r = controleur->cycle(tSimule);
  Serial.println(r.json.c_str());
  tSimule += 10;
  delay(100);
}

// Orchestration d'un cycle DDF — US-G1 : le même coeur tourne en env `sim` et `real`,
// seule la SourceMesures change (SourceScenario en sim, pilotes capteurs en real).
#pragma once

#include <string>
#include <vector>

#include "ddf/alertes/alertes.h"
#include "ddf/diagnostic/diagnostic.h"
#include "ddf/modele/parametres.h"
#include "ddf/acquisition/scenario.h"
#include "ddf/surete/surete.h"
#include "ddf/modele/thermo.h"

namespace ddf {

class SourceMesures {
 public:
  virtual ~SourceMesures() = default;
  virtual Echantillon lire(long t) = 0;
};

// Source de l'env `sim` : rejoue un scénario déterministe (US-G2).
class SourceScenario : public SourceMesures {
 public:
  explicit SourceScenario(const GenerateurScenario& g) : g_(g) {}
  Echantillon lire(long t) override { return g_.echantillon(t); }

 private:
  GenerateurScenario g_;
};

constexpr float SEUIL_MARCHE_COMPRESSEUR_A = 0.5f;

// Compresseur considéré en marche si son courant valide dépasse le seuil.
bool compresseurEnMarche(const Echantillon& e);

struct ResultatCycle {
  Echantillon echantillon;
  GrandeursDerivees derivees;
  bool compresseurOn;
  SortieDiagnostic diagnostic;
  EtatSurete surete;
  std::vector<ActionNotification> notifications;
  std::string ligneCsv;
  std::string json;
};

class ControleurDdf {
 public:
  ControleurDdf(SourceMesures& source, const TableParametres& parametres, float courantNominalA,
                bool bypassPhysique = false, const TableFluide& fluide = tableR404A());

  void definirReference(const ReferenceSaine& ref);
  void definirContacts(const std::vector<Contact>& contacts);
  void acquitter();  // US-D1 CA4
  // US-C1 CA3 : réarmement manuel après verrouillage (3 coupures/h), sur place uniquement
  // (console USB ou page web admin). La sûreté reste maître : HP encore excessive = toujours coupé.
  void reamorcerSurete();

  ResultatCycle cycle(long t);

 private:
  SourceMesures& source_;
  float courantNominal_;
  bool bypass_;
  const TableFluide& fluide_;
  bool referenceParDefaut_;
  MoteurDiagnostic moteur_;
  GestionSurete surete_;
  GestionNotifications notifications_;
};

}  // namespace ddf

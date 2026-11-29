// Message JSON du tableau de bord temps réel (WebSocket) — US-E2 (AGENTS.md, PRD-3).
// Sérialisation sans bibliothèque externe pour rester testable sur PC et léger sur ESP32.
#pragma once

#include <string>

#include "ddf/diagnostic/diagnostic.h"
#include "ddf/surete/surete.h"
#include "ddf/modele/thermo.h"

namespace ddf {

// {"ts":"…Z","voies":{"T_REF":78.4,…},"derivees":{"TSAT_EV":…},"diag":{"etat":"CONFIRME",
//  "defaut":"F3","libelle":"…","score":1.00},"surete":{"coupe":false,"cause":"","verrou":false,
//  "bypass":false},"reference":"apprise"}
// Une mesure non OK vaut null (jamais 0) ; les nombres utilisent le point décimal.
std::string etatJson(const Echantillon& e, const GrandeursDerivees& g, const SortieDiagnostic& d,
                     const EtatSurete& s, bool referenceParDefaut);

}  // namespace ddf

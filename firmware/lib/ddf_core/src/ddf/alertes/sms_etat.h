// Interrogation à distance par SMS « ETAT » — US-D3 (AGENTS.md, PRD-3), sans internet.
// Un contact actif envoie « ETAT » à la SIM de l'armoire ; elle répond par un SMS de mesures.
#pragma once

#include <string>
#include <vector>

#include "ddf/alertes/gsm.h"
#include "ddf/diagnostic/diagnostic.h"
#include "ddf/modele/thermo.h"
#include "ddf/surete/surete.h"

namespace ddf {

// « ETAT » (casse et espaces ignorés).
bool estDemandeEtat(const char* texte);

// Seul un contact actif obtient une réponse (pas de fuite de mesures vers un numéro inconnu).
bool demandeEtatValide(const SmsRecu& sms, const std::vector<Contact>& contacts);

// Ex. « CF-01 ETAT NORMAL Tenc=-17.6C HP=18.2b BP=1.02b SH=7.9K SC=4.1K APP=12.3K U=220V CMP=OK ».
// ASCII, <= 160 caractères ; mesure invalide = « ? » (jamais 0).
std::string formaterSmsEtat(const char* installation, const Echantillon& e, const GrandeursDerivees& g,
                            const SortieDiagnostic& d, const EtatSurete& s);

}  // namespace ddf

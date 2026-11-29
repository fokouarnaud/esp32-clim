// Journal des actions de sûreté (entité ActionSurete, PRD-4) — US-C1, US-C2 « bypass journalisé ».
// Une ligne est produite à chaque CHANGEMENT d'état du relais, du bypass ou du verrouillage.
#pragma once

#include <string>
#include <vector>

#include "ddf/surete/surete.h"

namespace ddf {

enum class TypeActionSurete : unsigned char {
  COUPURE, REAUTORISATION, BYPASS_ACTIVE, BYPASS_DESACTIVE, VERROUILLAGE, DEVERROUILLAGE
};

struct ActionSurete {
  long ts;
  TypeActionSurete type;
  CauseSurete cause;
};

const char* texteActionSurete(TypeActionSurete t);
const char* texteCauseSurete(CauseSurete c);

class JournalSurete {
 public:
  // Retourne les actions nouvelles de ce cycle (à écrire sur SD et afficher).
  std::vector<ActionSurete> traiter(long t, const EtatSurete& e);

  // Ligne CSV « ts_iso;action;cause\n » pour /log/surete.csv.
  static std::string ligneCsv(const ActionSurete& a);

 private:
  EtatSurete prec_{false, CauseSurete::AUCUNE, false, false};
};

}  // namespace ddf

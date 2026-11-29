#include "ddf/surete/journal_surete.h"

#include "ddf/journal/journal.h"

namespace ddf {

const char* texteActionSurete(TypeActionSurete t) {
  switch (t) {
    case TypeActionSurete::COUPURE: return "COUPURE";
    case TypeActionSurete::REAUTORISATION: return "REAUTORISATION";
    case TypeActionSurete::BYPASS_ACTIVE: return "BYPASS_ACTIVE";
    case TypeActionSurete::BYPASS_DESACTIVE: return "BYPASS_DESACTIVE";
    case TypeActionSurete::VERROUILLAGE: return "VERROUILLAGE";
    case TypeActionSurete::DEVERROUILLAGE: return "DEVERROUILLAGE";
  }
  return "?";
}

const char* texteCauseSurete(CauseSurete c) {
  switch (c) {
    case CauseSurete::HP_MAX: return "HP_MAX";
    case CauseSurete::I_MAX: return "I_MAX";
    case CauseSurete::U_MIN: return "U_MIN";
    case CauseSurete::AUCUNE: return "";
  }
  return "?";
}

std::vector<ActionSurete> JournalSurete::traiter(long t, const EtatSurete& e) {
  std::vector<ActionSurete> v;
  if (e.verrouille != prec_.verrouille)
    v.push_back({t, e.verrouille ? TypeActionSurete::VERROUILLAGE : TypeActionSurete::DEVERROUILLAGE,
                 e.verrouille ? e.cause : prec_.cause});
  if (e.bypass != prec_.bypass)
    v.push_back({t, e.bypass ? TypeActionSurete::BYPASS_ACTIVE : TypeActionSurete::BYPASS_DESACTIVE,
                 CauseSurete::AUCUNE});
  if (e.couperCompresseur != prec_.couperCompresseur)
    v.push_back({t, e.couperCompresseur ? TypeActionSurete::COUPURE : TypeActionSurete::REAUTORISATION,
                 e.couperCompresseur ? e.cause : prec_.cause});
  prec_ = e;
  return v;
}

std::string JournalSurete::ligneCsv(const ActionSurete& a) {
  return formaterIso8601(a.ts) + ';' + texteActionSurete(a.type) + ';' + texteCauseSurete(a.cause) + '\n';
}

}  // namespace ddf

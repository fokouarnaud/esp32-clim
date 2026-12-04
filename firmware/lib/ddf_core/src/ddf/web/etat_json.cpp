#include "ddf/web/etat_json.h"

#include <cstdio>

#include "ddf/journal/journal.h"
#include "ddf/surete/fiche_surete.h"
#include "ddf/surete/journal_surete.h"

namespace ddf {

namespace {

std::string nombre(const Mesure& m) {
  if (!m.estValide()) return "null";
  char t[24];
  std::snprintf(t, sizeof t, "%.6g", static_cast<double>(m.valeur));
  return t;
}

std::string chaine(const char* s) {
  std::string r = "\"";
  for (const char* p = s; *p != '\0'; ++p) {
    if (*p == '"' || *p == '\\') r.push_back('\\');
    if (static_cast<unsigned char>(*p) >= 0x20) r.push_back(*p);
  }
  return r + "\"";
}

const char* texteEtat(EtatDiagnostic e) {
  switch (e) {
    case EtatDiagnostic::AUCUN: return "AUCUN";
    case EtatDiagnostic::INHIBE: return "INHIBE";
    case EtatDiagnostic::SUSPECT: return "SUSPECT";
    case EtatDiagnostic::CONFIRME: return "CONFIRME";
  }
  return "?";
}

const char* booleen(bool b) { return b ? "true" : "false"; }

}  // namespace

std::string etatJson(const Echantillon& e, const GrandeursDerivees& g, const SortieDiagnostic& d,
                     const EtatSurete& s, bool referenceParDefaut) {
  std::string j = "{\"ts\":" + chaine(formaterIso8601(e.ts).c_str()) + ",\"voies\":{";
  for (std::size_t i = 0; i < NB_VOIES; ++i) {
    if (i > 0) j += ',';
    j += chaine(codeVoieTexte(static_cast<CodeVoie>(i))) + ':' + nombre(e.mesures[i]);
  }
  j += "},\"derivees\":{\"TSAT_EV\":" + nombre(g.tsatEvap) + ",\"TSAT_CD\":" + nombre(g.tsatCond) +
       ",\"SH\":" + nombre(g.surchauffe) + ",\"SC\":" + nombre(g.sousRefroid) +
       ",\"APP_CD\":" + nombre(g.approcheCond) + ",\"DT_REF\":" + nombre(g.dtRefoulement) +
       ",\"I_CMP_N\":" + nombre(g.iCmpNorm) + "}";
  const Defaut* def = catalogueDefaut(d.defaut);
  char score[16];
  std::snprintf(score, sizeof score, "%.2f", static_cast<double>(d.score));
  j += ",\"diag\":{\"etat\":" + chaine(texteEtat(d.etat)) +
       ",\"defaut\":" + (def != nullptr ? chaine(def->codeTexte) : std::string("null")) +
       ",\"libelle\":" + (def != nullptr ? chaine(def->libelle) : std::string("null")) +
       ",\"score\":" + score + "}";
  const FicheSurete* fs = s.couperCompresseur ? ficheSurete(s.cause) : nullptr;
  j += std::string(",\"surete\":{\"coupe\":") + booleen(s.couperCompresseur) +
       ",\"cause\":" + chaine(texteCauseSurete(s.cause)) +
       ",\"causeLibelle\":" + (fs != nullptr ? chaine(fs->libelle) : std::string("null")) +
       ",\"action\":" + (fs != nullptr ? chaine(fs->action) : std::string("null")) + ",\"verrou\":" + booleen(s.verrouille) +
       ",\"bypass\":" + booleen(s.bypass) + "}";
  j += std::string(",\"reference\":") + (referenceParDefaut ? "\"par_defaut\"" : "\"apprise\"") + "}";
  return j;
}

}  // namespace ddf

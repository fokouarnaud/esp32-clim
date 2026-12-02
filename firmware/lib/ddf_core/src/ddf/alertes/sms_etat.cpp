#include "ddf/alertes/sms_etat.h"

#include <cctype>
#include <cstdio>

#include "ddf/surete/journal_surete.h"

namespace ddf {

namespace {

// « nom=valeur+unité », ou « nom=? » si la mesure n'est pas valide.
std::string champ(const char* nom, const Mesure& m, int decimales, const char* unite) {
  char t[32];
  if (m.estValide())
    std::snprintf(t, sizeof t, " %s=%.*f%s", nom, decimales, static_cast<double>(m.valeur), unite);
  else
    std::snprintf(t, sizeof t, " %s=?", nom);
  return t;
}

const char* etatCourt(EtatDiagnostic e) {
  switch (e) {
    case EtatDiagnostic::AUCUN: return "NORMAL";
    case EtatDiagnostic::INHIBE: return "INHIBE";
    case EtatDiagnostic::SUSPECT: return "SUSPECT";
    case EtatDiagnostic::CONFIRME: return "CONFIRME";
  }
  return "?";
}

}  // namespace

bool estDemandeEtat(const char* texte) {
  if (texte == nullptr) return false;
  std::string s;
  for (const char* p = texte; *p != '\0'; ++p)
    if (!std::isspace(static_cast<unsigned char>(*p)))
      s.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(*p))));
  return s == "etat";
}

bool demandeEtatValide(const SmsRecu& sms, const std::vector<Contact>& contacts) {
  if (!estDemandeEtat(sms.texte.c_str())) return false;
  for (const Contact& c : contacts)
    if (c.actif && c.numero == sms.numero) return true;
  return false;
}

std::string formaterSmsEtat(const char* installation, const Echantillon& e, const GrandeursDerivees& g,
                            const SortieDiagnostic& d, const EtatSurete& s) {
  std::string r = std::string(installation) + " ETAT " + etatCourt(d.etat);
  const Defaut* def = catalogueDefaut(d.defaut);
  if (def != nullptr && d.etat != EtatDiagnostic::AUCUN) r += std::string(" ") + def->codeTexte;
  r += champ("Tenc", e.m(CodeVoie::T_AMB), 1, "C");
  r += champ("HP", e.m(CodeVoie::P_HP), 1, "b");
  r += champ("BP", e.m(CodeVoie::P_BP), 2, "b");
  r += champ("SH", g.surchauffe, 1, "K");
  r += champ("SC", g.sousRefroid, 1, "K");
  r += champ("APP", g.approcheCond, 1, "K");
  r += champ("U", e.m(CodeVoie::U_SEC), 0, "V");
  r += s.couperCompresseur ? std::string(" CMP=COUPE ") + texteCauseSurete(s.cause) : std::string(" CMP=OK");
  if (s.verrouille) r += " VERROU";
  if (s.bypass) r += " BYPASS";
  if (r.size() > SMS_LONGUEUR_MAX) r.resize(SMS_LONGUEUR_MAX);
  return r;
}

}  // namespace ddf

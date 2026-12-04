#include "ddf/alertes/signalisation.h"

#include <cstdio>

namespace ddf {

namespace {

std::string limiter(std::string s) {
  if (s.size() > OLED_COLONNES) s.resize(OLED_COLONNES);
  return s;
}

std::string nombre(const Mesure& m, const char* format) {
  if (!m.estValide()) return "--";
  char t[16];
  std::snprintf(t, sizeof t, format, static_cast<double>(m.valeur));
  return t;
}

const char* texteCause(CauseSurete c) {
  switch (c) {
    case CauseSurete::HP_MAX: return "HP";
    case CauseSurete::I_MAX: return "I";
    case CauseSurete::U_MIN: return "U";
    default: return "";
  }
}

const char* texteEtat(EtatDiagnostic e) {
  switch (e) {
    case EtatDiagnostic::SUSPECT: return "SUSPECT";
    case EtatDiagnostic::CONFIRME: return "CONFIRME";
    case EtatDiagnostic::INHIBE: return "INHIBE";
    default: return "OK";
  }
}

}  // namespace

EtatSignalisation SignalisationLocale::evaluer(long t, const SortieDiagnostic& diag,
                                               const EtatSurete& surete) {
  const CodeDefaut confirme =
      diag.etat == EtatDiagnostic::CONFIRME ? diag.defaut : CodeDefaut::AUCUN;
  dernier_ = confirme;
  if (silence_ && (t >= finSilence_ || (confirme != CodeDefaut::AUCUN && confirme != defautSilencie_)))
    silence_ = false;
  if (surete.couperCompresseur && !coupe_) silence_ = false;  // nouvelle coupure de sûreté
  coupe_ = surete.couperCompresseur;

  const bool alarme = confirme != CodeDefaut::AUCUN || surete.couperCompresseur;
  Voyant v = Voyant::ETEINT;
  if (alarme) v = Voyant::FIXE;
  else if (diag.etat == EtatDiagnostic::SUSPECT) v = Voyant::CLIGNOTANT;
  return EtatSignalisation{alarme && !silence_, v};
}

void SignalisationLocale::couperBuzzer(long t) {
  silence_ = true;
  finSilence_ = t + DUREE_SILENCE_BUZZER_S;
  defautSilencie_ = dernier_;
}

TexteOled formaterOled(const Mesure& tAmb, const Mesure& pHp, const Mesure& pBp,
                       const SortieDiagnostic& diag, const EtatSurete& surete) {
  TexteOled o;
  o.lignes[0] = limiter("T enc: " + nombre(tAmb, "%.1f") + " C");
  o.lignes[1] = limiter("HP " + nombre(pHp, "%.1f") + " BP " + nombre(pBp, "%.1f") + " bar");
  if (surete.couperCompresseur)
    o.lignes[2] = limiter(std::string("COUPURE ") + texteCause(surete.cause) +
                          (surete.verrouille ? " VERROU" : ""));
  else if (surete.bypass)
    o.lignes[2] = "BYPASS";
  else
    o.lignes[2] = limiter(std::string("Etat: ") + texteEtat(diag.etat));
  const Defaut* d = catalogueDefaut(diag.defaut);
  o.lignes[3] = d != nullptr ? limiter(std::string(d->codeTexte) + " " + d->libelle) : "Aucun defaut";
  return o;
}

}  // namespace ddf

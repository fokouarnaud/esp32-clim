#include "ddf/controleur.h"

#include "ddf/web/etat_json.h"
#include "ddf/journal/journal.h"
#include "ddf/diagnostic/reference.h"

namespace ddf {

namespace {

bool entreeActive(const Mesure& m) { return m.estValide() && m.valeur >= 0.5f; }

ModeEchantillon mode(const Echantillon& e, const SortieDiagnostic& d, const EtatSurete& s) {
  if (s.bypass) return ModeEchantillon::BYPASS;
  if (entreeActive(e.m(CodeVoie::DEGIV))) return ModeEchantillon::DEGIVRAGE;
  if (entreeActive(e.m(CodeVoie::PORTE))) return ModeEchantillon::PORTE;
  if (d.etat == EtatDiagnostic::INHIBE) return ModeEchantillon::DEMARRAGE;
  return ModeEchantillon::NORMAL;
}

}  // namespace

bool compresseurEnMarche(const Echantillon& e) {
  const Mesure& i = e.m(CodeVoie::I_CMP);
  return i.estValide() && i.valeur > SEUIL_MARCHE_COMPRESSEUR_A;
}

ControleurDdf::ControleurDdf(SourceMesures& source, const TableParametres& parametres,
                             float courantNominalA, bool bypassPhysique, const TableFluide& fluide)
    : source_(source), courantNominal_(courantNominalA), bypass_(bypassPhysique), fluide_(fluide),
      referenceParDefaut_(true), moteur_(parametres.diagnostic()), surete_(parametres.surete()),
      notifications_(parametres.alertes()) {}

void ControleurDdf::definirReference(const ReferenceSaine& ref) {
  moteur_.definirReference(ref);
  referenceParDefaut_ = ref.estParDefaut;
}

void ControleurDdf::definirContacts(const std::vector<Contact>& contacts) {
  notifications_.definirContacts(contacts);
}

void ControleurDdf::acquitter() { notifications_.acquitter(); }

void ControleurDdf::reamorcerSurete() { surete_.reamorcerManuel(); }

ResultatCycle ControleurDdf::cycle(long t) {
  ResultatCycle r;
  r.echantillon = source_.lire(t);
  r.echantillon.ts = t;
  const Echantillon& e = r.echantillon;
  r.derivees = calculerGrandeurs(e, courantNominal_, fluide_);
  r.compresseurOn = compresseurEnMarche(e);
  r.diagnostic = moteur_.evaluer(e, extraireGrandeurs(e, r.derivees), r.compresseurOn);
  // La sûreté ne reçoit QUE HP, courant et tension : le diagnostic ne peut pas couper (US-C1 CA1).
  r.surete = surete_.evaluer(t, e.m(CodeVoie::P_HP), e.m(CodeVoie::I_CMP), e.m(CodeVoie::U_SEC), bypass_);
  const CodeDefaut confirme =
      r.diagnostic.etat == EtatDiagnostic::CONFIRME ? r.diagnostic.defaut : CodeDefaut::AUCUN;
  r.notifications = notifications_.traiter(t, confirme);
  r.ligneCsv = ligneCsv(e, mode(e, r.diagnostic, r.surete), r.compresseurOn, r.derivees, confirme, "");
  r.json = etatJson(e, r.derivees, r.diagnostic, r.surete, referenceParDefaut_);
  return r;
}

}  // namespace ddf

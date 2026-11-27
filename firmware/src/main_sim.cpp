// Point d'entrée de l'env `sim` (US-G1, US-G2) : rejoue un scénario NORMAL/F1..F10 à travers
// le MÊME ControleurDdf que l'env `real`, accéléré (1 cycle de 10 s simulées toutes les 100 ms).
// Sortie série : une ligne courte toutes les 60 s simulées et à chaque changement d'état.
// Voyants : GPIO2 = alarme (défaut confirmé), GPIO26 = relais de coupure excité.
#include <Arduino.h>

#include "ddf/controleur.h"
#include "ddf/supervision.h"

using namespace ddf;

namespace {
const int BROCHE_VOYANT_ALARME = 2;
const int BROCHE_RELAIS = 26;
const ParametresScenario kScenario;
SourceScenario source(GenerateurScenario(static_cast<CodeDefaut>(SCENARIO), 2024, kScenario));
ControleurDdf* controleur = nullptr;
long tSimule = 0;
EtatDiagnostic etatPrec = EtatDiagnostic::AUCUN;
CodeDefaut defautPrec = CodeDefaut::AUCUN;

const char* texteEtat(EtatDiagnostic e) {
  switch (e) {
    case EtatDiagnostic::INHIBE: return "INHIBE";
    case EtatDiagnostic::SUSPECT: return "SUSPECT";
    case EtatDiagnostic::CONFIRME: return "CONFIRME";
    default: return "AUCUN";
  }
}
}  // namespace

void setup() {
  // Fail-safe d'abord : relais au repos avant toute autre initialisation (US-C1 CA2).
  pinMode(BROCHE_RELAIS, OUTPUT);
  digitalWrite(BROCHE_RELAIS, niveauBrocheAuDemarrage(LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
  pinMode(BROCHE_VOYANT_ALARME, OUTPUT);
  Serial.begin(115200);
  static TableParametres parametres;
  static ControleurDdf c(source, parametres, kScenario.courantNominalA);
  controleur = &c;
  Serial.printf("CF-DDF sim : %s\n", descriptionScenario(static_cast<CodeDefaut>(SCENARIO)));

  // US-B1 : apprentissage de la référence saine sur 24 h simulées de fonctionnement NORMAL
  // (sans lui, les seuils de littérature sont trop larges pour confirmer un défaut modéré).
  const GenerateurScenario sain(CodeDefaut::AUCUN, 7, kScenario);
  ApprentissageReference apprentissage;
  for (long t = 0; t <= 24L * 3600L; t += 10) {
    const Echantillon e = sain.echantillon(t);
    apprentissage.ajouter(t, extraireGrandeurs(e, calculerGrandeurs(e, sain.courantNominal())), t >= 300, false);
  }
  ReferenceSaine ref = referenceParDefaut();
  const bool acceptee = apprentissage.terminer(ref) == ResultatApprentissage::ACCEPTE;
  if (acceptee) c.definirReference(ref);
  Serial.printf("Apprentissage 24 h : %s\n", acceptee ? "reference apprise" : "REFUS, seuils par defaut");
}

void loop() {
  const ResultatCycle r = controleur->cycle(tSimule);
  const bool alarme = r.diagnostic.etat == EtatDiagnostic::CONFIRME;
  digitalWrite(BROCHE_VOYANT_ALARME, alarme ? HIGH : LOW);
  digitalWrite(BROCHE_RELAIS,
               niveauBrocheRelais(r.surete.couperCompresseur, LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
  const bool changement = r.diagnostic.etat != etatPrec || r.diagnostic.defaut != defautPrec;
  if (changement || tSimule % 60 == 0) {
    const Defaut* d = catalogueDefaut(r.diagnostic.defaut);
    const Mesure& t = r.echantillon.m(CodeVoie::T_AMB);
    Serial.printf("t=%lds etat=%s defaut=%s T_AMB=%.1f SH=%.1f relais=%s\n", tSimule,
                  texteEtat(r.diagnostic.etat), d != nullptr ? d->codeTexte : "-",
                  t.estValide() ? t.valeur : -999.0f,
                  r.derivees.surchauffe.estValide() ? r.derivees.surchauffe.valeur : -999.0f,
                  r.surete.couperCompresseur ? "COUPE" : "OK");
  }
  etatPrec = r.diagnostic.etat;
  defautPrec = r.diagnostic.defaut;
  tSimule += 10;
  delay(100);
}

// Env `sim_capteurs` (US-G1/G3) : simulation Velxio AVEC sondes et capteurs câblés.
// Mêmes pilotes que l'env `real` (PCF8574, DHT, transmetteurs de pression) sur des composants
// Velxio. Viennent du modèle : les 5 températures (le DS18B20 n'existe qu'en option payante dans
// Velxio), I compresseur, I ventilateur, U secteur, porte et dégivrage.
// Réglages par défaut = point de fonctionnement sain : on provoque un défaut en tournant
// un potentiomètre de pression.
#include <Adafruit_SSD1306.h>
#include <Arduino.h>

#include "ddf/controleur.h"
#include "ddf/signalisation.h"
#include "ddf/source_capteurs.h"
#include "ddf/source_hybride.h"
#include "ddf/supervision.h"
#include "hal_real/adaptateurs.h"

using namespace ddf;

namespace {
constexpr int BROCHE_RELAIS = 2;  // comme l'env real : NPN actif haut sur GPIO2
hal::OneWireArduino oneWire(BrochageReel().brocheOneWire);  // non câblé en simulation
hal::I2cArduino i2c;
hal::AdcArduino adc;
hal::DhtArduino dht(4, DHT22);  // Velxio fournit un DHT22 ; le montage réel a un DHT11
Pcf8574Es pcf(i2c);
SourceCapteurs capteurs(oneWire, dht, adc, pcf, AffectationSondes{});
const ParametresScenario kModele;
SourceScenario modele(GenerateurScenario(CodeDefaut::AUCUN, 2024, kModele));
SourceHybride source(capteurs, modele);
TableParametres parametres;
ControleurDdf* controleur = nullptr;
SignalisationLocale signalisation;
Adafruit_SSD1306 ecran(128, 64, &Wire, -1);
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

float val(const Mesure& m) { return m.estValide() ? m.valeur : -999.0f; }
}  // namespace

void setup() {
  digitalWrite(BROCHE_RELAIS, niveauBrocheAuDemarrage(LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
  pinMode(BROCHE_RELAIS, OUTPUT);  // fail-safe d'abord
  Wire.begin(21, 22);
  pcf.initialiser();
  Serial.begin(115200);
  analogSetAttenuation(ADC_11db);
  dht.begin();
  capteurs.initialiser();
  Serial.println("CF-DDF sim_capteurs : DHT22, pressions HP/BP cablees ; temperatures du modele");
  // PORTE et DEGIV restent sur le modèle : dans Velxio, les entrées d'un composant personnalisé
  // ne voient pas le niveau imposé par un interrupteur passif (limite du simulateur ; la lecture
  // PCF8574 est couverte par test_pcf8574 et le sera sur la carte réelle).
  for (CodeVoie v : {CodeVoie::T_ACO, CodeVoie::HR_LOC, CodeVoie::P_HP, CodeVoie::P_BP})
    source.utiliserCapteur(v, true);

  static ControleurDdf c(source, parametres, kModele.courantNominalA);
  controleur = &c;
  // US-B1 : référence apprise sur 24 h simulées du modèle sain (mêmes valeurs que les réglages).
  const GenerateurScenario sain(CodeDefaut::AUCUN, 7, kModele);
  ApprentissageReference a;
  for (long t = 0; t <= 24L * 3600L; t += 10) {
    const Echantillon e = sain.echantillon(t);
    a.ajouter(t, extraireGrandeurs(e, calculerGrandeurs(e, sain.courantNominal())), t >= 300, false);
  }
  ReferenceSaine ref = referenceParDefaut();
  if (a.terminer(ref) == ResultatApprentissage::ACCEPTE) c.definirReference(ref);
  ecran.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  Serial.println("Pret : tourner un reglage pour provoquer un defaut.");
}

void loop() {
  const ResultatCycle r = controleur->cycle(tSimule);
  const EtatSignalisation sig = signalisation.evaluer(tSimule, r.diagnostic, r.surete);
  digitalWrite(BROCHE_RELAIS, niveauBrocheRelais(r.surete.couperCompresseur, LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
  pcf.appliquerSorties(sig.buzzer, sig.voyant != Voyant::ETEINT);
  const bool changement = r.diagnostic.etat != etatPrec || r.diagnostic.defaut != defautPrec;
  if (changement || tSimule % 60 == 0) {
    const Defaut* d = catalogueDefaut(r.diagnostic.defaut);
    const Echantillon& e = r.echantillon;
    Serial.printf("t=%lds etat=%s defaut=%s T_AMB=%.1f T_ASP=%.1f HP=%.2f BP=%.2f T_ACO=%.1f porte=%.0f degiv=%.0f SH=%.1f\n",
                  tSimule, texteEtat(r.diagnostic.etat), d != nullptr ? d->codeTexte : "-",
                  val(e.m(CodeVoie::T_AMB)), val(e.m(CodeVoie::T_ASP)), val(e.m(CodeVoie::P_HP)),
                  val(e.m(CodeVoie::P_BP)), val(e.m(CodeVoie::T_ACO)), val(e.m(CodeVoie::PORTE)), val(e.m(CodeVoie::DEGIV)),
                  val(r.derivees.surchauffe));
  }
  const TexteOled o = formaterOled(r.echantillon.m(CodeVoie::T_AMB), r.echantillon.m(CodeVoie::P_HP),
                                   r.echantillon.m(CodeVoie::P_BP), r.diagnostic, r.surete);
  ecran.clearDisplay();
  ecran.setTextColor(SSD1306_WHITE);
  for (std::size_t i = 0; i < OLED_LIGNES; ++i) {
    ecran.setCursor(0, static_cast<int16_t>(i * 16));
    ecran.print(o.lignes[i].c_str());
  }
  ecran.display();
  etatPrec = r.diagnostic.etat;
  defautPrec = r.diagnostic.defaut;
  tSimule += 10;
  delay(200);
}

// Env `sim_capteurs` (US-G1/G3) : simulation velxio.dev AVEC sondes et capteurs câblés.
// Mêmes pilotes que l'env `real` sur de vrais modèles de composants : 5 DS18B20 sur le bus 1-Wire
// (GPIO13), DHT22, transmetteurs de pression (potentiomètres après pont), ILS / opto (interrupteurs
// sur GPIO39 / GPIO14), buzzer / voyant (GPIO25 / GPIO26), relais (GPIO2), OLED.
// Viennent du modèle : I compresseur, I ventilateur, U secteur (pas de SCT-013 ni de ZMPT101B
// dans aucun simulateur) et les températures si les 5 sondes ne sont pas trouvées.
// Réglages par défaut = point de fonctionnement sain : on provoque un défaut en tournant
// un potentiomètre, en changeant la température d'une sonde ou en ouvrant la porte.
#include <Adafruit_SSD1306.h>
#include <Arduino.h>

#include "ddf/controleur.h"
#include "ddf/alertes/signalisation.h"
#include "ddf/acquisition/source_capteurs.h"
#include "ddf/acquisition/source_hybride.h"
#include "ddf/surete/supervision.h"
#include "ddf/acquisition/tor.h"
#include "hal_real/adaptateurs.h"

using namespace ddf;

namespace {
constexpr int BROCHE_RELAIS = 2;  // comme l'env real : NPN actif haut sur GPIO2
const CodeVoie kSondes[5] = {CodeVoie::T_REF, CodeVoie::T_LIQ, CodeVoie::T_EVI, CodeVoie::T_ASP, CodeVoie::T_AMB};
hal::OneWireArduino oneWire(BrochageReel().brocheOneWire);
hal::AdcArduino adc;
hal::DhtArduino dht(4, DHT22);  // le simulateur fournit un DHT22 ; le montage réel a un DHT11
hal::BrochesArduino gpio;
EsTor tor(gpio);
AffectationSondes affectation{};
SourceCapteurs* capteurs = nullptr;
const ParametresScenario kModele;
SourceScenario modele(GenerateurScenario(CodeDefaut::AUCUN, 2024, kModele));
SourceHybride* source = nullptr;
TableParametres parametres;
ControleurDdf* controleur = nullptr;
SignalisationLocale signalisation;
Adafruit_SSD1306 ecran(128, 64, &Wire, -1);
long tSimule = 0;
EtatDiagnostic etatPrec = EtatDiagnostic::AUCUN;
CodeDefaut defautPrec = CodeDefaut::AUCUN;

float val(const Mesure& m) { return m.estValide() ? m.valeur : -999.0f; }
}  // namespace

void setup() {
  digitalWrite(BROCHE_RELAIS, niveauBrocheAuDemarrage(LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
  pinMode(BROCHE_RELAIS, OUTPUT);  // fail-safe d'abord
  gpio.configurer(tor.brochage());
  Wire.begin(21, 22);
  Serial.begin(115200);
  analogSetAttenuation(ADC_11db);
  dht.begin();

  // Sondes : découverte sur le bus (ordre de recherche = ordre de câblage du diagramme).
  const int n = oneWire.chercher(affectation);
  Serial.printf("DS18B20 trouvees : %d (attendu 5)\n", n);
  for (int i = 0; i < n; ++i) {
    Serial.printf("  sonde %d : ", i);
    for (int k = 0; k < 8; ++k) Serial.printf("%02X", affectation.sondes[i].o[k]);
    Serial.println();
  }
  // Le simulateur attribue lui-même les adresses ROM : on identifie chaque sonde par sa
  // température, au plus près du point sain du modèle (sur l'armoire : include/sondes.h).
  const GenerateurScenario sain(CodeDefaut::AUCUN, 7, kModele);
  const Echantillon e0 = sain.echantillon(3000);
  float attendues[5];
  for (int v = 0; v < 5; ++v) attendues[v] = e0.m(kSondes[v]).valeur;
  if (n == 5) {
    Ds18b20Bus bus(oneWire);
    bus.lancerConversion();
    delay(800);
    float lues[5];
    for (int i = 0; i < 5; ++i) {
      const Mesure m = bus.lire(affectation.sondes[i]);
      lues[i] = m.estValide() ? m.valeur : NAN;
    }
    AdresseOneWire trouvees[5];
    for (int i = 0; i < 5; ++i) trouvees[i] = affectation.sondes[i];
    if (affecterParTemperature(trouvees, lues, 5, attendues, affectation))
      Serial.println("Sondes identifiees par leur temperature");
  }
  static SourceCapteurs c(oneWire, dht, adc, tor, affectation);
  capteurs = &c;
  capteurs->initialiser();
  static SourceHybride h(*capteurs, modele);
  source = &h;
  for (CodeVoie v : {CodeVoie::T_ACO, CodeVoie::HR_LOC, CodeVoie::P_HP, CodeVoie::P_BP, CodeVoie::PORTE,
                     CodeVoie::DEGIV})
    source->utiliserCapteur(v, true);
  if (n == 5)
    for (CodeVoie v : kSondes) source->utiliserCapteur(v, true);
  Serial.println(n == 5 ? "Temperatures : sondes DS18B20" : "Temperatures : modele (sondes absentes)");

  for (int v = 0; v < 5; ++v) Serial.printf("  sain %s = %.1f degC\n", codeVoieTexte(kSondes[v]), attendues[v]);

  static ControleurDdf ctl(*source, parametres, kModele.courantNominalA);
  controleur = &ctl;
  // US-B1 : référence apprise sur 24 h simulées du modèle sain (mêmes valeurs que les réglages).
  ApprentissageReference a;
  for (long t = 0; t <= 24L * 3600L; t += 10) {
    const Echantillon e = sain.echantillon(t);
    a.ajouter(t, extraireGrandeurs(e, calculerGrandeurs(e, sain.courantNominal())), t >= 300, false);
  }
  ReferenceSaine ref = referenceParDefaut();
  if (a.terminer(ref) == ResultatApprentissage::ACCEPTE) ctl.definirReference(ref);
  ecran.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  Serial.println("Pret : tourner un reglage pour provoquer un defaut.");
}

void loop() {
  const ResultatCycle r = controleur->cycle(tSimule);
  const EtatSignalisation sig = signalisation.evaluer(tSimule, r.diagnostic, r.surete);
  digitalWrite(BROCHE_RELAIS, niveauBrocheRelais(r.surete.couperCompresseur, LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
  tor.appliquerSorties(sig.buzzer, sig.voyant != Voyant::ETEINT);
  const bool changement = r.diagnostic.etat != etatPrec || r.diagnostic.defaut != defautPrec;
  if (changement || tSimule % 60 == 0) {
    const Defaut* d = catalogueDefaut(r.diagnostic.defaut);
    const Echantillon& e = r.echantillon;
    Serial.printf("t=%lds etat=%s defaut=%s T_REF=%.1f T_LIQ=%.1f T_EVI=%.1f T_ASP=%.1f T_AMB=%.1f HP=%.2f BP=%.2f "
                  "T_ACO=%.1f porte=%.0f degiv=%.0f SH=%.1f\n",
                  tSimule, texteEtatDiagnostic(r.diagnostic.etat), d != nullptr ? d->codeTexte : "-",
                  val(e.m(CodeVoie::T_REF)), val(e.m(CodeVoie::T_LIQ)), val(e.m(CodeVoie::T_EVI)),
                  val(e.m(CodeVoie::T_ASP)), val(e.m(CodeVoie::T_AMB)), val(e.m(CodeVoie::P_HP)),
                  val(e.m(CodeVoie::P_BP)), val(e.m(CodeVoie::T_ACO)), val(e.m(CodeVoie::PORTE)),
                  val(e.m(CodeVoie::DEGIV)), val(r.derivees.surchauffe));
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

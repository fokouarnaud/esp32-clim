// US-A1 — SourceCapteurs (env real) : assemblage des 14 voies depuis des pilotes simulés.
#include <unity.h>

#include <cmath>
#include <map>
#include <vector>

#include "ddf/acquisition/ds18b20.h"

#include "ddf/acquisition/source_capteurs.h"
#include "ddf/surete/surete.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// --- Faux composants -----------------------------------------------------------------
std::uint8_t crcRef(const std::uint8_t* b, std::size_t n) {
  std::uint8_t c = 0;
  for (std::size_t i = 0; i < n; ++i) {
    std::uint8_t x = b[i];
    for (int k = 0; k < 8; ++k) { const bool m = (c ^ x) & 1; c >>= 1; if (m) c ^= 0x8C; x >>= 1; }
  }
  return c;
}

AdresseOneWire adresse(std::uint8_t serie) {
  AdresseOneWire a{{0x28, 0xAA, 0x10, 0x20, 0x30, 0x40, serie, 0}};
  a.o[7] = crcRef(a.o, 7);
  return a;
}

// Faux bus 1-Wire : une température (°C) par numéro de série ; NAN = sonde débranchée.
class FauxOneWire : public BusOneWire {
 public:
  std::map<std::uint8_t, float> t;
  int conversions = 0;
  bool reinitialiser() override { etat_ = 0; sel_ = -1; lect_.clear(); adr_.clear(); return true; }
  void ecrireOctet(std::uint8_t b) override {
    if (etat_ == 0) { if (b == 0xCC) etat_ = 2; else if (b == 0x55) etat_ = 1; return; }
    if (etat_ == 1) { adr_.push_back(b); if (adr_.size() == 8) { if (crcRef(adr_.data(), 7) == adr_[7]) sel_ = adr_[6]; etat_ = 2; } return; }
    if (b == 0x44) ++conversions;
    if (b == 0xBE && sel_ >= 0 && t.count(static_cast<std::uint8_t>(sel_)) && !std::isnan(t[sel_])) {
      const std::int16_t brut = static_cast<std::int16_t>(std::lround(t[sel_] * 16.0f));
      std::uint8_t sp[9] = {static_cast<std::uint8_t>(brut & 0xFF), static_cast<std::uint8_t>((brut >> 8) & 0xFF), 0, 0, 0x7F, 0xFF, 0x0C, 0x10, 0};
      sp[8] = crcRef(sp, 8);
      lect_.assign(sp, sp + 9);
    }
  }
  std::uint8_t lireOctet() override {
    if (lect_.empty()) return 0xFF;
    const std::uint8_t b = lect_.front();
    lect_.erase(lect_.begin());
    return b;
  }

 private:
  int etat_ = 0, sel_ = -1;
  std::vector<std::uint8_t> adr_, lect_;
};

class FauxDht : public LecteurDht {
 public:
  bool ok = true;
  float t = 31.0f, h = 55.0f;
  bool lire(float& tc, float& hr) override { tc = t; hr = h; return ok; }
};

class FauxAdc : public EntreeAnalogique {
 public:
  std::map<int, float> volts;
  std::map<int, float> amplitude;  // codes crête
  std::map<int, float> milieu;     // point milieu (codes), 2048 par défaut
  std::uint16_t lireBrut(int) override { return 0; }
  float lireVolts(int b) override { return volts[b]; }
  // Lecture avec tirage interne vers la masse : une entrée reliée (transmetteur + pont) bouge à peine,
  // une entrée en l'air tombe à ~0 V. Par défaut : entrée reliée (89 % de la tension libre).
  std::map<int, float> voltsTireBas;
  float lireVoltsTireBas(int b) override { return voltsTireBas.count(b) ? voltsTireBas[b] : 0.89f * volts[b]; }
  void echantillonner(int b, std::uint16_t* s, std::size_t n, unsigned periodeUs) override {
    for (std::size_t k = 0; k < n; ++k) {
      const double t = k * periodeUs * 1e-6;
      s[k] = static_cast<std::uint16_t>((milieu.count(b) ? milieu[b] : 2048.0) + amplitude[b] * std::sin(2.0 * 3.14159265358979 * 50.0 * t));
    }
  }
};

// GPIO tout-ou-rien : par défaut opto bloqué (dégivrage inactif, 1, tirage côté opto).
// Broche absente de `niveau` = en l'air : suit le tirage interne imposé.
class FaussesBroches : public BrochesNumeriques {
 public:
  std::map<int, bool> niveau{{14, true}};
  bool lire(int b) override { return niveau.count(b) ? niveau[b] : true; }
  bool lireAvecTirage(int b, bool haut) override { return niveau.count(b) ? niveau[b] : haut; }
  void ecrire(int b, bool v) override { niveau[b] = v; }
};

// Réseau de l'ILS (interfaces.md) : 10 k vers 3,3 V et ILS + 10 k vers la masse côté ILS,
// 100 k vers la masse côté carte -> fermée 1,57 V ; ouverte 3,0 V ; câble absent 0 V.
constexpr float V_PORTE_FERMEE = 1.57f, V_PORTE_OUVERTE = 3.0f;

AffectationSondes affectation() {
  AffectationSondes a;
  for (int i = 0; i < 5; ++i) a.sondes[i] = adresse(static_cast<std::uint8_t>(i + 1));
  return a;
}

struct Banc {
  FauxOneWire ow;
  FauxDht dht;
  FauxAdc adc;
  FaussesBroches gpio;
  EsTor tor{gpio};
  BrochageReel b;
  SourceCapteurs src{ow, dht, adc, tor, affectation(), b};
  Banc() {
    for (int i = 1; i <= 5; ++i) ow.t[static_cast<std::uint8_t>(i)] = -18.0f;
    adc.volts[b.adcHp] = 2.5f * 0.545f;           // 17,25 bar (pont 10 k / 12 k)
    adc.volts[b.adcBp] = 0.9f * 0.545f;           // 1,03 bar
    adc.amplitude[b.adcICmp] = 370.0f;            // 370/sqrt2 * 0.0081 = 2,12 A
    adc.amplitude[b.adcIVev] = 130.0f;
    adc.amplitude[b.adcUSec] = 760.0f;            // 760/sqrt2 * 0.41 = 220 V
    adc.volts[b.adcPorte] = V_PORTE_FERMEE;
  }
};

void test_initialisation_lance_une_conversion() {
  Banc k;
  TEST_ASSERT_TRUE(k.src.initialiser());
  TEST_ASSERT_EQUAL_INT(1, k.ow.conversions);
}

void test_initialisation_refuse_une_adresse_invalide() {
  Banc k;
  AffectationSondes a = affectation();
  a.sondes[2].o[7] ^= 0xFF;
  SourceCapteurs s{k.ow, k.dht, k.adc, k.tor, a, k.b};
  TEST_ASSERT_FALSE(s.initialiser());
}

void test_chaque_lecture_relance_la_conversion_suivante() {
  Banc k;
  k.src.initialiser();
  k.src.lire(0);
  k.src.lire(10);
  TEST_ASSERT_EQUAL_INT(3, k.ow.conversions);
}

void test_toutes_les_voies_sont_lues() {
  Banc k;
  k.src.initialiser();
  const Echantillon e = k.src.lire(1234);
  TEST_ASSERT_EQUAL_INT32(1234, e.ts);
  for (std::size_t i = 0; i < NB_VOIES; ++i) TEST_ASSERT_TRUE_MESSAGE(e.mesures[i].estValide(), codeVoieTexte(static_cast<CodeVoie>(i)));
  TEST_ASSERT_FLOAT_WITHIN(0.1f, -18.0f, e.m(CodeVoie::T_AMB).valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 17.25f, e.m(CodeVoie::P_HP).valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 31.0f, e.m(CodeVoie::T_ACO).valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.5f, 55.0f, e.m(CodeVoie::HR_LOC).valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.1f, 2.12f, e.m(CodeVoie::I_CMP).valeur);
  TEST_ASSERT_FLOAT_WITHIN(3.0f, 220.0f, e.m(CodeVoie::U_SEC).valeur);
  TEST_ASSERT_EQUAL_FLOAT(0.0f, e.m(CodeVoie::PORTE).valeur);
  TEST_ASSERT_EQUAL_FLOAT(0.0f, e.m(CodeVoie::DEGIV).valeur);
}

void test_pince_absente_courants_invalides_jamais_zero() {
  // US-A1 CA4 : sans SCT-013 (entrée sans point milieu), I_CMP et I_VEV sont invalides (F10),
  // jamais 0 A, qui voudrait dire « compresseur à l'arrêt ».
  Banc k;
  k.src.initialiser();
  k.adc.milieu[BrochageReel().adcICmp] = 30.0f;
  k.adc.amplitude[BrochageReel().adcICmp] = 10.0f;
  k.adc.milieu[BrochageReel().adcIVev] = 0.0f;
  k.adc.amplitude[BrochageReel().adcIVev] = 0.0f;
  const Echantillon e = k.src.lire(10);
  TEST_ASSERT_FALSE(e.m(CodeVoie::I_CMP).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::I_VEV).estValide());
}

void test_transmetteur_absent_entree_en_l_air_pression_invalide() {
  // Carte nue : GPIO32/33 en l'air lisent une tension quelconque (relevé : 6,24 bar affichés).
  // Avec le tirage interne vers la masse, l'entrée tombe à ~0 V : P_HP invalide (F10), jamais
  // une pression inventée qui pourrait déclencher ou masquer HP_MAX.
  Banc k;
  k.src.initialiser();
  k.adc.volts[k.b.adcHp] = 1.4f;
  k.adc.voltsTireBas[k.b.adcHp] = 0.02f;
  const Echantillon e = k.src.lire(10);
  TEST_ASSERT_FALSE(e.m(CodeVoie::P_HP).estValide());
  TEST_ASSERT_TRUE(e.m(CodeVoie::P_BP).estValide());  // BP reliée : mesurée normalement
}

void test_transmetteur_relie_au_minimum_reste_mesure() {
  // 0 bar : 0,5 V x 0,545 = 0,27 V ; avec le tirage interne ~0,24 V : l'entrée est bien reliée.
  Banc k;
  k.src.initialiser();
  k.adc.volts[k.b.adcBp] = 0.5f * 0.545f;
  k.adc.voltsTireBas[k.b.adcBp] = 0.24f;
  const Echantillon e = k.src.lire(10);
  TEST_ASSERT_TRUE(e.m(CodeVoie::P_BP).estValide());
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 0.0f, e.m(CodeVoie::P_BP).valeur);
}

void test_chaque_sonde_sur_sa_voie() {
  Banc k;
  k.src.initialiser();
  k.ow.t[1] = 25.0f;  // sonde 1 = T_REF à +25 °C, les autres à -18 °C
  const Echantillon e = k.src.lire(0);
  TEST_ASSERT_FLOAT_WITHIN(0.1f, 25.0f, e.m(CodeVoie::T_REF).valeur);
  TEST_ASSERT_FLOAT_WITHIN(0.1f, -18.0f, e.m(CodeVoie::T_LIQ).valeur);
}

void test_etalonnage_applique() {
  Banc k;
  k.src.initialiser();
  Voie v[NB_VOIES];
  for (std::size_t i = 0; i < NB_VOIES; ++i) v[i] = voieParDefaut(static_cast<CodeVoie>(i));
  v[static_cast<int>(CodeVoie::T_AMB)].offset = 0.5f;
  k.src.definirVoies(v);
  TEST_ASSERT_FLOAT_WITHIN(0.1f, -17.5f, k.src.lire(0).m(CodeVoie::T_AMB).valeur);
}

void test_pannes_rendent_les_voies_invalides() {
  Banc k;
  k.src.initialiser();
  k.ow.t[4] = NAN;                       // sonde T_ASP débranchée
  k.dht.ok = false;                      // DHT11 muet
  k.adc.volts[k.b.adcBp] = 0.0f;         // fil BP coupé
  k.adc.volts[k.b.adcPorte] = 0.0f;      // câble de l'ILS absent : 100 k vers la masse
  const Echantillon e = k.src.lire(0);
  TEST_ASSERT_FALSE(e.m(CodeVoie::T_ASP).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::T_ACO).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::HR_LOC).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::P_BP).estValide());
  // Câble d'ILS absent : PORTE invalide (F10), jamais « fermée » silencieuse.
  TEST_ASSERT_FALSE(e.m(CodeVoie::PORTE).estValide());
  TEST_ASSERT_TRUE(e.m(CodeVoie::T_REF).estValide());  // les autres restent bonnes
  TEST_ASSERT_TRUE(e.m(CodeVoie::P_HP).estValide());
}

void test_dht11_hors_plage_invalide() {
  Banc k;
  k.dht.t = 55.0f;  // > 50 °C : hors plage DHT11
  k.src.initialiser();
  TEST_ASSERT_TRUE(k.src.lire(0).m(CodeVoie::T_ACO).qualite == Qualite::HORS_PLAGE);
}

void test_entrees_tor_porte_et_degivrage() {
  Banc k;
  k.adc.volts[k.b.adcPorte] = V_PORTE_OUVERTE;  // ILS ouvert : porte ouverte
  k.gpio.niveau[14] = false;                     // opto passant : dégivrage actif
  k.src.initialiser();
  const Echantillon e = k.src.lire(0);
  TEST_ASSERT_EQUAL_FLOAT(1.0f, e.m(CodeVoie::PORTE).valeur);
  TEST_ASSERT_EQUAL_FLOAT(1.0f, e.m(CodeVoie::DEGIV).valeur);
}

// Carte nue (aucun capteur) : porte et dégivrage invalides, jamais « fermée » / « arrêté ».
void test_carte_nue_porte_et_degivrage_invalides() {
  Banc k;
  k.adc.volts[k.b.adcPorte] = 0.0f;
  k.gpio.niveau.erase(14);  // opto absent : GPIO14 en l'air
  k.src.initialiser();
  const Echantillon e = k.src.lire(0);
  TEST_ASSERT_FALSE(e.m(CodeVoie::PORTE).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::DEGIV).estValide());
}

void test_porte_fermee_valide_au_seuil_bas() {
  Banc k;
  k.src.initialiser();
  k.adc.volts[k.b.adcPorte] = ConfigCapteurs().vPorteAbsenteMax + 0.05f;
  const Mesure p = k.src.lire(0).m(CodeVoie::PORTE);
  TEST_ASSERT_TRUE(p.estValide());
  TEST_ASSERT_EQUAL_FLOAT(0.0f, p.valeur);
}

// Opto branché mais côté 230 V non raccordé (ou minuterie HS) : aucun dégivrage vu depuis plus
// de 24 h, alors qu'il en faut plusieurs par jour -> DEGIV invalide (F10) ; un dégivrage la rétablit.
void test_aucun_degivrage_depuis_24_h_invalide() {
  Banc k;
  k.src.initialiser();
  const long max = ConfigCapteurs().degivrageMaxAbsentS;
  TEST_ASSERT_TRUE(k.src.lire(1000).m(CodeVoie::DEGIV).estValide());
  TEST_ASSERT_TRUE(k.src.lire(1000 + max).m(CodeVoie::DEGIV).estValide());
  TEST_ASSERT_FALSE(k.src.lire(1000 + max + 1).m(CodeVoie::DEGIV).estValide());
  k.gpio.niveau[14] = false;  // un dégivrage
  TEST_ASSERT_TRUE(k.src.lire(1000 + max + 2).m(CodeVoie::DEGIV).estValide());
  k.gpio.niveau[14] = true;
  TEST_ASSERT_TRUE(k.src.lire(1000 + max + 3).m(CodeVoie::DEGIV).estValide());
}

void test_chaine_complete_avec_le_controleur() {
  Banc k;
  k.src.initialiser();
  ControleurDdf c(k.src, TableParametres(), 3.0f);
  const ResultatCycle r = c.cycle(0);
  TEST_ASSERT_TRUE(r.derivees.tsatCond.estValide());
  TEST_ASSERT_TRUE(r.compresseurOn);
  TEST_ASSERT_FALSE(r.surete.couperCompresseur);
}

// Simulation : sondes découvertes dans un ordre quelconque, rangées par température attendue.
void test_affectation_par_temperature() {
  AdresseOneWire trouvees[5];
  for (int i = 0; i < 5; ++i) trouvees[i] = adresse(static_cast<std::uint8_t>(10 + i));
  const float lues[5] = {-22.0f, -18.1f, -28.9f, 37.5f, 87.0f};    // ordre de découverte
  const float attendues[5] = {87.1f, 37.7f, -28.8f, -22.1f, -18.2f};  // T_REF..T_AMB
  AffectationSondes a{};
  TEST_ASSERT_TRUE(affecterParTemperature(trouvees, lues, 5, attendues, a));
  TEST_ASSERT_EQUAL_UINT8(14, a.sondes[0].o[6]);  // T_REF <- 87,0
  TEST_ASSERT_EQUAL_UINT8(13, a.sondes[1].o[6]);  // T_LIQ <- 37,5
  TEST_ASSERT_EQUAL_UINT8(12, a.sondes[2].o[6]);  // T_EVI <- -28,9
  TEST_ASSERT_EQUAL_UINT8(10, a.sondes[3].o[6]);  // T_ASP <- -22,0
  TEST_ASSERT_EQUAL_UINT8(11, a.sondes[4].o[6]);  // T_AMB <- -18,1
}

void test_affectation_par_temperature_refusee_si_incomplete() {
  AdresseOneWire trouvees[5];
  for (int i = 0; i < 5; ++i) trouvees[i] = adresse(static_cast<std::uint8_t>(10 + i));
  const float lues[5] = {-22.0f, NAN, -28.9f, 37.5f, 87.0f};
  const float attendues[5] = {87.1f, 37.7f, -28.8f, -22.1f, -18.2f};
  AffectationSondes a{};
  TEST_ASSERT_FALSE(affecterParTemperature(trouvees, lues, 5, attendues, a));
  TEST_ASSERT_FALSE(affecterParTemperature(trouvees, lues, 4, attendues, a));
}

// Capteur de tension débranché sur l'armoire : la voie U_SEC devient invalide (F10) et la sûreté
// ne coupe pas le compresseur sur une fausse sous-tension (bug observé le 03/12/2026 sur banc nu).
void test_capteur_tension_debranche_invalide_et_pas_de_coupure() {
  Banc k;
  k.src.initialiser();
  k.adc.milieu[k.b.adcUSec] = 30.0f;  // entrée tirée vers la masse, plus de point milieu
  k.adc.amplitude[k.b.adcUSec] = 20.0f;
  const Echantillon e = k.src.lire(0);
  TEST_ASSERT_FALSE(e.m(CodeVoie::U_SEC).estValide());
  GestionSurete s;
  TEST_ASSERT_TRUE(s.evaluer(400, e.m(CodeVoie::P_HP), e.m(CodeVoie::I_CMP), e.m(CodeVoie::U_SEC), false).cause
                   == CauseSurete::AUCUNE);
}

void test_vraie_sous_tension_reste_mesuree() {
  Banc k;
  k.src.initialiser();
  k.adc.amplitude[k.b.adcUSec] = 500.0f;  // 145 V
  const Mesure u = k.src.lire(0).m(CodeVoie::U_SEC);
  TEST_ASSERT_TRUE(u.estValide());
  TEST_ASSERT_FLOAT_WITHIN(3.0f, 145.0f, u.valeur);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_initialisation_lance_une_conversion);
  RUN_TEST(test_initialisation_refuse_une_adresse_invalide);
  RUN_TEST(test_chaque_lecture_relance_la_conversion_suivante);
  RUN_TEST(test_toutes_les_voies_sont_lues);
  RUN_TEST(test_chaque_sonde_sur_sa_voie);
  RUN_TEST(test_pince_absente_courants_invalides_jamais_zero);
  RUN_TEST(test_transmetteur_absent_entree_en_l_air_pression_invalide);
  RUN_TEST(test_transmetteur_relie_au_minimum_reste_mesure);
  RUN_TEST(test_etalonnage_applique);
  RUN_TEST(test_pannes_rendent_les_voies_invalides);
  RUN_TEST(test_capteur_tension_debranche_invalide_et_pas_de_coupure);
  RUN_TEST(test_vraie_sous_tension_reste_mesuree);
  RUN_TEST(test_dht11_hors_plage_invalide);
  RUN_TEST(test_entrees_tor_porte_et_degivrage);
  RUN_TEST(test_carte_nue_porte_et_degivrage_invalides);
  RUN_TEST(test_porte_fermee_valide_au_seuil_bas);
  RUN_TEST(test_aucun_degivrage_depuis_24_h_invalide);
  RUN_TEST(test_chaine_complete_avec_le_controleur);
  RUN_TEST(test_affectation_par_temperature);
  RUN_TEST(test_affectation_par_temperature_refusee_si_incomplete);
  return UNITY_END();
}

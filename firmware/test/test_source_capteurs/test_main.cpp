// US-A1 — SourceCapteurs (env real) : assemblage des 14 voies depuis des pilotes simulés.
#include <unity.h>

#include <cmath>
#include <map>
#include <vector>

#include "ddf/source_capteurs.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// --- Faux composants -----------------------------------------------------------------
class FauxSpi : public BusSpi {  // registres MAX31865 par CS
 public:
  std::map<int, std::vector<std::uint8_t>> regs;
  std::vector<std::uint8_t>& r(int cs) { auto& v = regs[cs]; if (v.size() < 8) v.resize(8, 0); return v; }
  void transferer(int cs, const std::uint8_t* tx, std::uint8_t* rx, std::size_t n) override {
    auto& v = r(cs);
    const bool w = tx[0] & 0x80;
    std::uint8_t a = tx[0] & 0x7F;
    for (std::size_t i = 1; i < n; ++i, ++a) {
      if (w) { std::uint8_t x = tx[i]; if (a == 0 && (x & 0x02)) { v[7] = 0; x &= ~0x02; } v[a] = x; }
      else rx[i] = v[a & 7];
    }
  }
  void rtd(int cs, std::uint16_t reg) { r(cs)[1] = reg >> 8; r(cs)[2] = reg & 0xFF; }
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
  std::uint16_t lireBrut(int) override { return 0; }
  float lireVolts(int b) override { return volts[b]; }
  void echantillonner(int b, std::uint16_t* s, std::size_t n, unsigned periodeUs) override {
    for (std::size_t k = 0; k < n; ++k) {
      const double t = k * periodeUs * 1e-6;
      s[k] = static_cast<std::uint16_t>(2048.0 + amplitude[b] * std::sin(2.0 * 3.14159265358979 * 50.0 * t));
    }
  }
};

class FauxI2c : public BusI2c {
 public:
  std::uint8_t broches = 0xF7;  // porte fermée (P3=0), pas de dégivrage (P4=1)
  bool repond = true;
  bool ecrire(std::uint8_t, const std::uint8_t*, std::size_t) override { return repond; }
  bool lire(std::uint8_t, std::uint8_t* d, std::size_t) override { *d = broches; return repond; }
};

struct Banc {
  FauxSpi spi;
  FauxDht dht;
  FauxAdc adc;
  FauxI2c i2c;
  Pcf8574Es pcf{i2c};
  BrochageReel b;
  SourceCapteurs src{spi, dht, adc, pcf, b};
  Banc() {
    for (int cs : b.csPt100) spi.rtd(cs, 14166);  // -18 °C partout
    adc.volts[b.adcHp] = 2.5f * 0.66f;            // 17,25 bar
    adc.volts[b.adcBp] = 0.9f * 0.66f;            // 1,03 bar
    adc.amplitude[b.adcICmp] = 370.0f;            // 370/sqrt2 * 0.0081 = 2,12 A
    adc.amplitude[b.adcIVev] = 130.0f;
    adc.amplitude[b.adcUSec] = 760.0f;            // 760/sqrt2 * 0.41 = 220 V
  }
};

void test_initialisation_configure_les_5_max31865() {
  Banc k;
  TEST_ASSERT_TRUE(k.src.initialiser());
  for (int cs : k.b.csPt100) TEST_ASSERT_EQUAL_HEX8(0xD1, k.spi.r(cs)[0]);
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

void test_chaque_pt100_sur_sa_ligne_cs() {
  Banc k;
  k.src.initialiser();
  k.spi.rtd(k.b.csPt100[0], 16724);  // T_REF à +25 °C, les autres à -18 °C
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
  k.spi.rtd(k.b.csPt100[3], 14167);      // faute sur T_ASP
  k.dht.ok = false;                      // DHT11 muet
  k.adc.volts[k.b.adcBp] = 0.0f;         // fil BP coupé
  k.i2c.repond = false;                  // PCF8574 muet
  const Echantillon e = k.src.lire(0);
  TEST_ASSERT_FALSE(e.m(CodeVoie::T_ASP).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::T_ACO).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::HR_LOC).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::P_BP).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::PORTE).estValide());
  TEST_ASSERT_FALSE(e.m(CodeVoie::DEGIV).estValide());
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
  k.i2c.broches = 0xFF & ~0x10;  // porte ouverte (P3=1), dégivrage actif (P4=0)
  k.src.initialiser();
  const Echantillon e = k.src.lire(0);
  TEST_ASSERT_EQUAL_FLOAT(1.0f, e.m(CodeVoie::PORTE).valeur);
  TEST_ASSERT_EQUAL_FLOAT(1.0f, e.m(CodeVoie::DEGIV).valeur);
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

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_initialisation_configure_les_5_max31865);
  RUN_TEST(test_toutes_les_voies_sont_lues);
  RUN_TEST(test_chaque_pt100_sur_sa_ligne_cs);
  RUN_TEST(test_etalonnage_applique);
  RUN_TEST(test_pannes_rendent_les_voies_invalides);
  RUN_TEST(test_dht11_hors_plage_invalide);
  RUN_TEST(test_entrees_tor_porte_et_degivrage);
  RUN_TEST(test_chaine_complete_avec_le_controleur);
  return UNITY_END();
}

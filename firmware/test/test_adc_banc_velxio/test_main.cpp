// US-G1/G3 — banc velxio.dev : les modules de courant (DFRobot SEN0098, 40 mV/A) et de tension
// (Seeed Grove AC Voltage Sensor, 9 mV/V) de velxio.dev sortent un niveau CONTINU image de la valeur
// efficace. L'adaptateur le change en signal 50 Hz centré sur le point milieu, pour que le cœur
// (valeur efficace, plausibilité de U_SEC, F9, I_MAX) traite exactement ce qu'il traite sur
// l'armoire avec les SCT-013 et le ZMPT101B.
#include <unity.h>

#include <cmath>
#include <cstdint>
#include <map>
#include <vector>

#include "ddf/acquisition/capteurs.h"
#include "ddf/acquisition/source_capteurs.h"
#include "ddf/hal/adc_banc_velxio.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// ADC factice : une tension continue par broche (sortie du module simulé).
class AdcContinu : public EntreeAnalogique {
 public:
  std::map<int, float> volts;
  std::uint16_t lireBrut(int b) override { return static_cast<std::uint16_t>(std::lround(volts[b] / 3.3f * 4095.0f)); }
  float lireVolts(int b) override { return volts[b]; }
  void echantillonner(int b, std::uint16_t* s, std::size_t n, unsigned) override {
    for (std::size_t i = 0; i < n; ++i) s[i] = lireBrut(b);
  }
};

const ConfigCapteurs kCfg;
const BrochageReel kB;

AdcBancVelxio banc(AdcContinu& brut) { return AdcBancVelxio(brut, modulesBancVelxio(kB, kCfg)); }

std::vector<std::uint16_t> signal(AdcBancVelxio& a, int broche) {
  std::vector<std::uint16_t> s(kCfg.nEchantillonsRms);
  a.echantillonner(broche, s.data(), s.size(), kCfg.periodeEchantillonUs);
  return s;
}

void test_module_courant_3_amperes_lu_comme_un_sct013() {
  AdcContinu brut;
  AdcBancVelxio a = banc(brut);
  brut.volts[kB.adcICmp] = 510.0f * 5.0f / 1024.0f + 0.04f * (3.0f + 0.34f);  // loi du modèle velxio.dev
  const auto s = signal(a, kB.adcICmp);
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 3.0f, valeurEfficace(s.data(), s.size(), kCfg.coefICmp));
}

void test_module_courant_ventilateur_0_3_ampere() {
  AdcContinu brut;
  AdcBancVelxio a = banc(brut);
  brut.volts[kB.adcIVev] = 510.0f * 5.0f / 1024.0f + 0.04f * (0.3f + 0.34f);
  const auto s = signal(a, kB.adcIVev);
  TEST_ASSERT_FLOAT_WITHIN(0.02f, 0.3f, valeurEfficace(s.data(), s.size(), kCfg.coefIVev));
}

void test_module_tension_220_volts_passe_les_controles_de_l_armoire() {
  AdcContinu brut;
  AdcBancVelxio a = banc(brut);
  brut.volts[kB.adcUSec] = 0.15f + 0.009f * 220.0f;
  const auto u = signal(a, kB.adcUSec);
  TEST_ASSERT_FLOAT_WITHIN(2.0f, 220.0f,
                           tensionSecteur(u.data(), u.size(), kCfg.coefUSec, kCfg.milieuUSec, kCfg.uPlausibleMinV));
}

void test_sous_tension_170_volts_reste_mesuree() {
  AdcContinu brut;
  AdcBancVelxio a = banc(brut);
  brut.volts[kB.adcUSec] = 0.15f + 0.009f * 170.0f;
  const auto u = signal(a, kB.adcUSec);
  TEST_ASSERT_FLOAT_WITHIN(2.0f, 170.0f,
                           tensionSecteur(u.data(), u.size(), kCfg.coefUSec, kCfg.milieuUSec, kCfg.uPlausibleMinV));
}

void test_module_tension_debranche_donne_une_tension_invalide() {
  AdcContinu brut;
  AdcBancVelxio a = banc(brut);
  brut.volts[kB.adcUSec] = 0.0f;
  const auto u = signal(a, kB.adcUSec);
  TEST_ASSERT_TRUE(std::isnan(tensionSecteur(u.data(), u.size(), kCfg.coefUSec, kCfg.milieuUSec, kCfg.uPlausibleMinV)));
}

void test_jamais_d_ecretage_meme_au_maximum_du_module() {
  AdcContinu brut;
  AdcBancVelxio a = banc(brut);
  brut.volts[kB.adcICmp] = 3.3f;
  for (std::uint16_t v : signal(a, kB.adcICmp)) {
    TEST_ASSERT_TRUE(v > 0);
    TEST_ASSERT_TRUE(v < 4095);
  }
}

void test_pressions_et_autres_broches_inchangees() {
  AdcContinu brut;
  AdcBancVelxio a = banc(brut);
  brut.volts[kB.adcBp] = 0.8f;
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.8f, a.lireVolts(kB.adcBp));
  TEST_ASSERT_EQUAL_UINT16(brut.lireBrut(kB.adcBp), a.lireBrut(kB.adcBp));
  for (std::uint16_t v : signal(a, kB.adcBp)) TEST_ASSERT_EQUAL_UINT16(brut.lireBrut(kB.adcBp), v);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_module_courant_3_amperes_lu_comme_un_sct013);
  RUN_TEST(test_module_courant_ventilateur_0_3_ampere);
  RUN_TEST(test_module_tension_220_volts_passe_les_controles_de_l_armoire);
  RUN_TEST(test_sous_tension_170_volts_reste_mesuree);
  RUN_TEST(test_module_tension_debranche_donne_une_tension_invalide);
  RUN_TEST(test_jamais_d_ecretage_meme_au_maximum_du_module);
  RUN_TEST(test_pressions_et_autres_broches_inchangees);
  return UNITY_END();
}

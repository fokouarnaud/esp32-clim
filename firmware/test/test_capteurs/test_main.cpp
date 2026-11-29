// US-A1 — conversions capteurs : pression 0,5-4,5 V, valeur efficace.
#include <unity.h>

#include <cmath>
#include <cstdint>
#include <vector>

#include "ddf/acquisition/capteurs.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// --- Pression ---------------------------------------------------------------------
const TransmetteurPression HP{34.5f, 0.66f};  // 0-500 psi

void test_pression_lineaire_entre_0_5_et_4_5_volts() {
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 0.0f, pressionDepuisTensionAdc(HP, 0.5f * 0.66f));
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 34.5f, pressionDepuisTensionAdc(HP, 4.5f * 0.66f));
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 17.25f, pressionDepuisTensionAdc(HP, 2.5f * 0.66f));
}

void test_pression_fil_coupe_ou_court_circuit_donne_nan() {
  TEST_ASSERT_TRUE(std::isnan(pressionDepuisTensionAdc(HP, 0.0f)));
  TEST_ASSERT_TRUE(std::isnan(pressionDepuisTensionAdc(HP, 0.3f * 0.66f)));
  TEST_ASSERT_TRUE(std::isnan(pressionDepuisTensionAdc(HP, 4.8f * 0.66f)));
}

// --- Valeur efficace -------------------------------------------------------------
void test_valeur_efficace_d_une_sinusoide() {
  std::vector<std::uint16_t> s;
  for (int k = 0; k < 400; ++k)  // 20 périodes, offset 2048, amplitude 1000 codes
    s.push_back(static_cast<std::uint16_t>(2048.0 + 1000.0 * std::sin(2.0 * 3.14159265358979 * k / 20.0)));
  // RMS = 1000/sqrt(2) = 707,1 codes ; coefficient 0,01 A/code -> 7,07 A
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 7.071f, valeurEfficace(s.data(), s.size(), 0.01f));
}

void test_valeur_efficace_signal_continu_vaut_zero() {
  std::vector<std::uint16_t> s(100, 2048);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.0f, valeurEfficace(s.data(), s.size(), 0.01f));
}

void test_valeur_efficace_trop_peu_d_echantillons() {
  const std::uint16_t un = 2048;
  TEST_ASSERT_TRUE(std::isnan(valeurEfficace(&un, 1, 0.01f)));
  TEST_ASSERT_TRUE(std::isnan(valeurEfficace(nullptr, 0, 0.01f)));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_pression_lineaire_entre_0_5_et_4_5_volts);
  RUN_TEST(test_pression_fil_coupe_ou_court_circuit_donne_nan);
  RUN_TEST(test_valeur_efficace_d_une_sinusoide);
  RUN_TEST(test_valeur_efficace_signal_continu_vaut_zero);
  RUN_TEST(test_valeur_efficace_trop_peu_d_echantillons);
  return UNITY_END();
}

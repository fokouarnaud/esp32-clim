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

// --- Tension secteur : capteur débranché -> invalide, jamais « tension basse » (US-A1 CA4, US-C1) ---
const FenetreAlternatif MILIEU{1100, 3000};

std::vector<std::uint16_t> sinus(double milieu, double crete, std::size_t n = 200) {
  std::vector<std::uint16_t> s(n);
  for (std::size_t k = 0; k < n; ++k) {
    const double v = milieu + crete * std::sin(2.0 * 3.14159265358979 * 50.0 * k * 200e-6);
    s[k] = static_cast<std::uint16_t>(std::fmin(std::fmax(v, 0.0), 4095.0));
  }
  return s;
}

void test_tension_secteur_normale() {
  const auto s = sinus(2000.0, 760.0);  // 760/sqrt2 * 0.41 = 220 V
  TEST_ASSERT_FLOAT_WITHIN(3.0f, 220.0f, tensionSecteur(s.data(), s.size(), 0.41f, MILIEU, 80.0f));
}

void test_tension_secteur_basse_mais_plausible_reste_valide() {
  const auto s = sinus(2000.0, 500.0);  // 145 V : vraie sous-tension, doit rester mesurée (U_MIN)
  TEST_ASSERT_FLOAT_WITHIN(3.0f, 145.0f, tensionSecteur(s.data(), s.size(), 0.41f, MILIEU, 80.0f));
}

void test_tension_secteur_sans_point_milieu_est_invalide() {
  // Module débranché (entrée tirée à la masse) ou non alimenté : moyenne hors de la fenêtre.
  const auto bas = sinus(40.0, 30.0);
  const auto haut = sinus(3600.0, 200.0);
  TEST_ASSERT_TRUE(std::isnan(tensionSecteur(bas.data(), bas.size(), 0.41f, MILIEU, 80.0f)));
  TEST_ASSERT_TRUE(std::isnan(tensionSecteur(haut.data(), haut.size(), 0.41f, MILIEU, 80.0f)));
}

void test_tension_secteur_saturee_est_invalide() {
  const auto s = sinus(2000.0, 2500.0);  // écrêtée à 0 et 4095 : gain du module mal réglé
  TEST_ASSERT_TRUE(std::isnan(tensionSecteur(s.data(), s.size(), 0.41f, MILIEU, 80.0f)));
}

void test_tension_secteur_impossible_esp32_alimente_est_invalide() {
  // L'ESP32 est alimenté par ce même secteur : < 80 V lus = capteur en défaut, pas une sous-tension.
  const auto s = sinus(2000.0, 60.0);  // 17 V (bruit d'une entrée en l'air)
  TEST_ASSERT_TRUE(std::isnan(tensionSecteur(s.data(), s.size(), 0.41f, MILIEU, 80.0f)));
  TEST_ASSERT_TRUE(std::isnan(tensionSecteur(nullptr, 0, 0.41f, MILIEU, 80.0f)));
}

// --- Courants (SCT-013 sur point milieu ~1,3 V) : même principe que la tension, sans seuil bas
// (0 A est une vraie mesure : compresseur ou ventilateur à l'arrêt).
const FenetreAlternatif MILIEU_I{1000, 2600};

void test_courant_normal_autour_du_point_milieu() {
  const auto s = sinus(1638.0, 370.0);  // 370/sqrt2 * 0.0081 = 2,12 A
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 2.12f, courantEfficace(s.data(), s.size(), 0.0081f, MILIEU_I));
}

void test_courant_nul_compresseur_arrete_reste_valide() {
  const auto s = sinus(1638.0, 0.0);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, courantEfficace(s.data(), s.size(), 0.0081f, MILIEU_I));
}

void test_courant_sans_capteur_ni_point_milieu_est_invalide() {
  // Pince ou pont débranché : entrée en l'air ou à la masse (relevé sur la carte nue : 0,09 A affiché).
  const auto bas = sinus(40.0, 30.0);
  const auto haut = sinus(3600.0, 200.0);
  TEST_ASSERT_TRUE(std::isnan(courantEfficace(bas.data(), bas.size(), 0.0081f, MILIEU_I)));
  TEST_ASSERT_TRUE(std::isnan(courantEfficace(haut.data(), haut.size(), 0.0081f, MILIEU_I)));
  TEST_ASSERT_TRUE(std::isnan(courantEfficace(nullptr, 0, 0.0081f, MILIEU_I)));
}

void test_courant_sature_est_invalide() {
  const auto s = sinus(1638.0, 2500.0);  // écrêté : on ne sait pas combien de courant passe
  TEST_ASSERT_TRUE(std::isnan(courantEfficace(s.data(), s.size(), 0.0081f, MILIEU_I)));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_courant_normal_autour_du_point_milieu);
  RUN_TEST(test_courant_nul_compresseur_arrete_reste_valide);
  RUN_TEST(test_courant_sans_capteur_ni_point_milieu_est_invalide);
  RUN_TEST(test_courant_sature_est_invalide);
  RUN_TEST(test_pression_lineaire_entre_0_5_et_4_5_volts);
  RUN_TEST(test_pression_fil_coupe_ou_court_circuit_donne_nan);
  RUN_TEST(test_valeur_efficace_d_une_sinusoide);
  RUN_TEST(test_valeur_efficace_signal_continu_vaut_zero);
  RUN_TEST(test_valeur_efficace_trop_peu_d_echantillons);
  RUN_TEST(test_tension_secteur_normale);
  RUN_TEST(test_tension_secteur_basse_mais_plausible_reste_valide);
  RUN_TEST(test_tension_secteur_sans_point_milieu_est_invalide);
  RUN_TEST(test_tension_secteur_saturee_est_invalide);
  RUN_TEST(test_tension_secteur_impossible_esp32_alimente_est_invalide);
  return UNITY_END();
}

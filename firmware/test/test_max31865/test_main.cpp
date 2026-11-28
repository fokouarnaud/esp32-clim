// Pilote MAX31865 testé contre un faux composant SPI qui reproduit la carte des registres
// (datasheet MAX31865 : bit 7 de l'adresse = écriture, auto-incrément, bit 1 de config = effacer faute).
#include <unity.h>

#include <cmath>
#include <map>
#include <vector>

#include "ddf/max31865.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

class FauxMax31865 : public BusSpi {
 public:
  std::map<int, std::vector<std::uint8_t>> regs;  // par ligne CS
  std::vector<int> csActives;
  bool absent = false;
  int ecrituresConfig = 0;

  std::vector<std::uint8_t>& r(int cs) {
    auto& v = regs[cs];
    if (v.size() < 8) v.resize(8, 0);
    return v;
  }

  void transferer(int cs, const std::uint8_t* tx, std::uint8_t* rx, std::size_t n) override {
    csActives.push_back(cs);
    if (absent) { for (std::size_t i = 0; i < n; ++i) rx[i] = 0xFF; return; }
    auto& v = r(cs);
    const bool ecriture = tx[0] & 0x80;
    std::uint8_t a = tx[0] & 0x7F;
    rx[0] = 0;
    for (std::size_t i = 1; i < n; ++i, ++a) {
      if (ecriture) {
        std::uint8_t val = tx[i];
        if (a == max31865::REG_CONFIG) {
          ++ecrituresConfig;
          if (val & max31865::CFG_EFFACER_FAUTE) { v[max31865::REG_FAUTE] = 0; v[2] &= 0xFE; val &= ~max31865::CFG_EFFACER_FAUTE; }
        }
        v[a] = val;
      } else {
        rx[i] = v[a & 7];
      }
    }
  }

  void definirRtd(int cs, std::uint16_t registre16) {
    r(cs)[1] = static_cast<std::uint8_t>(registre16 >> 8);
    r(cs)[2] = static_cast<std::uint8_t>(registre16 & 0xFF);
  }
};

void test_initialisation_ecrit_la_configuration_3_fils_50hz() {
  FauxMax31865 f;
  Max31865 m(f, 5);
  TEST_ASSERT_TRUE(m.initialiser());
  TEST_ASSERT_EQUAL_HEX8(0xD1, f.r(5)[max31865::REG_CONFIG]);
  TEST_ASSERT_EQUAL_HEX8(max31865::CONFIG_PT100_3FILS_50HZ, 0xD1);
}

void test_initialisation_echoue_si_module_absent() {
  FauxMax31865 f;
  f.absent = true;
  Max31865 m(f, 5);
  TEST_ASSERT_FALSE(m.initialiser());
}

void test_lecture_temperature_sur_la_bonne_ligne_cs() {
  FauxMax31865 f;
  Max31865 m(f, 13);
  m.initialiser();
  f.definirRtd(13, 14166);  // 92,947 ohm -> -18 °C
  const LectureRtd l = m.lire();
  TEST_ASSERT_TRUE(l.temperature.estValide());
  TEST_ASSERT_FLOAT_WITHIN(0.1f, -18.0f, l.temperature.valeur);
  TEST_ASSERT_EQUAL_HEX8(0, l.faute);
  for (int cs : f.csActives) TEST_ASSERT_EQUAL_INT(13, cs);
}

// US-A1 CA4 : faute -> invalide, registre de faute rapporté puis effacé.
void test_faute_rapportee_puis_effacee() {
  FauxMax31865 f;
  Max31865 m(f, 5);
  m.initialiser();
  f.definirRtd(5, 14167);                  // bit 0 = faute
  f.r(5)[max31865::REG_FAUTE] = 0x84;      // RTD haut seuil + sonde ouverte
  const LectureRtd l = m.lire();
  TEST_ASSERT_FALSE(l.temperature.estValide());
  TEST_ASSERT_TRUE(std::isnan(l.temperature.valeur));
  TEST_ASSERT_EQUAL_HEX8(0x84, l.faute);
  TEST_ASSERT_EQUAL_HEX8(0, f.r(5)[max31865::REG_FAUTE]);         // effacée
  TEST_ASSERT_EQUAL_HEX8(0xD1, f.r(5)[max31865::REG_CONFIG]);     // config conservée
}

void test_resistance_hors_plage_physique_invalide() {
  FauxMax31865 f;
  Max31865 m(f, 5);
  m.initialiser();
  f.definirRtd(5, 0x0000);  // 0 ohm : court-circuit
  TEST_ASSERT_FALSE(m.lire().temperature.estValide());
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_initialisation_ecrit_la_configuration_3_fils_50hz);
  RUN_TEST(test_initialisation_echoue_si_module_absent);
  RUN_TEST(test_lecture_temperature_sur_la_bonne_ligne_cs);
  RUN_TEST(test_faute_rapportee_puis_effacee);
  RUN_TEST(test_resistance_hors_plage_physique_invalide);
  return UNITY_END();
}

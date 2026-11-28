// Pilote PCF8574 testé contre un faux bus I2C.
#include <unity.h>

#include <vector>

#include "ddf/pcf8574.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

class FauxI2c : public BusI2c {
 public:
  std::vector<std::uint8_t> ecrits;
  std::uint8_t adresseVue = 0;
  std::uint8_t broches = 0xFF;  // état lu sur les broches
  bool repond = true;
  bool ecrire(std::uint8_t a, const std::uint8_t* d, std::size_t n) override {
    adresseVue = a;
    if (!repond) return false;
    for (std::size_t i = 0; i < n; ++i) ecrits.push_back(d[i]);
    return true;
  }
  bool lire(std::uint8_t a, std::uint8_t* d, std::size_t n) override {
    adresseVue = a;
    if (!repond) return false;
    for (std::size_t i = 0; i < n; ++i) d[i] = broches;
    return true;
  }
};

void test_initialisation_tout_au_repos_entrees_a_un() {
  FauxI2c b;
  Pcf8574Es p(b);
  TEST_ASSERT_TRUE(p.initialiser());
  TEST_ASSERT_EQUAL_HEX8(0x20, b.adresseVue);
  TEST_ASSERT_EQUAL_HEX8(0xFF, b.ecrits.back());  // relais/buzzer/voyant au repos (HAUT), entrées à 1
}

void test_composant_absent_signale() {
  FauxI2c b;
  b.repond = false;
  Pcf8574Es p(b);
  TEST_ASSERT_FALSE(p.initialiser());
}

void test_sorties_actives_bas_et_entrees_preservees() {
  FauxI2c b;
  Pcf8574Es p(b, 0x27);
  p.initialiser();
  TEST_ASSERT_TRUE(p.appliquerSorties(false, true));
  TEST_ASSERT_EQUAL_HEX8(0x27, b.adresseVue);
  // buzzer au repos (P1 = 1), voyant allumé (P2 = 0), entrées et P0 libre à 1.
  TEST_ASSERT_EQUAL_HEX8(0xFB, b.ecrits.back());
  p.appliquerSorties(true, false);
  TEST_ASSERT_EQUAL_HEX8(0xFD, b.ecrits.back());
}

// Le relais de coupure n'est plus sur le PCF8574 (GPIO + transistor, fail-safe matériel) :
// P0 n'est jamais tiré à l'état bas.
void test_p0_jamais_pilote() {
  FauxI2c b;
  Pcf8574Es p(b);
  p.initialiser();
  for (int k = 0; k < 4; ++k) {
    p.appliquerSorties(k & 1, k & 2);
    TEST_ASSERT_TRUE(b.ecrits.back() & 0x01);
  }
}

void test_lecture_porte_et_degivrage() {
  FauxI2c b;
  Pcf8574Es p(b);
  EntreesTor e{};
  b.broches = 0xFF & ~pcf8574::BIT_PORTE;  // ILS fermé, opto bloqué
  TEST_ASSERT_TRUE(p.lireEntrees(e));
  TEST_ASSERT_FALSE(e.porteOuverte);
  TEST_ASSERT_FALSE(e.degivrage);
  b.broches = 0xFF & ~pcf8574::BIT_DEGIVRAGE;  // ILS ouvert, opto passant
  p.lireEntrees(e);
  TEST_ASSERT_TRUE(e.porteOuverte);
  TEST_ASSERT_TRUE(e.degivrage);
}

// Fil de l'ILS coupé : lu comme porte ouverte (le défaut se voit, F8 au bout de porte_max_s).
void test_fil_ils_coupe_lu_comme_porte_ouverte() {
  FauxI2c b;
  Pcf8574Es p(b);
  EntreesTor e{};
  b.broches = 0xFF;
  p.lireEntrees(e);
  TEST_ASSERT_TRUE(e.porteOuverte);
}

void test_lecture_echoue_si_bus_muet() {
  FauxI2c b;
  b.repond = false;
  Pcf8574Es p(b);
  EntreesTor e{};
  TEST_ASSERT_FALSE(p.lireEntrees(e));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_initialisation_tout_au_repos_entrees_a_un);
  RUN_TEST(test_composant_absent_signale);
  RUN_TEST(test_sorties_actives_bas_et_entrees_preservees);
  RUN_TEST(test_p0_jamais_pilote);
  RUN_TEST(test_lecture_porte_et_degivrage);
  RUN_TEST(test_fil_ils_coupe_lu_comme_porte_ouverte);
  RUN_TEST(test_lecture_echoue_si_bus_muet);
  return UNITY_END();
}

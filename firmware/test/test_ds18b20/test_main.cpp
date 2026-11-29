// Pilote DS18B20 testé contre un faux bus 1-Wire à plusieurs sondes (fiche technique Maxim).
// Références : note d'application Maxim 27 (CRC 0xA2), tableau 1 de la fiche DS18B20.
#include <unity.h>

#include <cmath>
#include <cstring>
#include <vector>

#include "ddf/acquisition/ds18b20.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

// CRC indépendant du code testé (algorithme bit à bit de la note AN27).
std::uint8_t crcRef(const std::uint8_t* b, std::size_t n) {
  std::uint8_t c = 0;
  for (std::size_t i = 0; i < n; ++i) {
    std::uint8_t x = b[i];
    for (int k = 0; k < 8; ++k) {
      const bool m = (c ^ x) & 1;
      c >>= 1;
      if (m) c ^= 0x8C;
      x >>= 1;
    }
  }
  return c;
}

AdresseOneWire adresse(std::uint8_t serie) {
  AdresseOneWire a{{0x28, 0xFF, 0x64, 0x1E, 0x0F, 0x16, serie, 0}};
  a.o[7] = crcRef(a.o, 7);
  return a;
}

struct Sonde {
  AdresseOneWire adr;
  std::int16_t brut;
  bool crcFaux;
};

class FauxOneWire : public BusOneWire {
 public:
  std::vector<Sonde> sondes;
  std::vector<std::uint8_t> ecrits;
  int conversions = 0;

  bool reinitialiser() override {
    etat_ = ATTENTE_ROM;
    selection_ = -1;
    lecture_.clear();
    return !sondes.empty();
  }
  void ecrireOctet(std::uint8_t b) override {
    ecrits.push_back(b);
    switch (etat_) {
      case ATTENTE_ROM:
        if (b == ds18b20::SKIP_ROM) { selection_ = -2; etat_ = ATTENTE_FONCTION; }
        else if (b == ds18b20::MATCH_ROM) { etat_ = ADRESSE; adr_.clear(); }
        break;
      case ADRESSE:
        adr_.push_back(b);
        if (adr_.size() == 8) {
          for (std::size_t i = 0; i < sondes.size(); ++i)
            if (std::memcmp(sondes[i].adr.o, adr_.data(), 8) == 0) selection_ = static_cast<int>(i);
          etat_ = ATTENTE_FONCTION;
        }
        break;
      case ATTENTE_FONCTION:
        if (b == ds18b20::CONVERT_T && selection_ == -2) ++conversions;
        if (b == ds18b20::READ_SCRATCHPAD && selection_ >= 0) {
          const Sonde& s = sondes[selection_];
          std::uint8_t sp[9] = {static_cast<std::uint8_t>(s.brut & 0xFF), static_cast<std::uint8_t>(s.brut >> 8),
                                0x4B, 0x46, 0x7F, 0xFF, 0x0C, 0x10, 0};
          sp[8] = static_cast<std::uint8_t>(crcRef(sp, 8) ^ (s.crcFaux ? 0x01 : 0x00));
          lecture_.assign(sp, sp + 9);
        }
        break;
    }
  }
  std::uint8_t lireOctet() override {
    if (lecture_.empty()) return 0xFF;  // personne ne tire la ligne : bus au repos à 1
    const std::uint8_t b = lecture_.front();
    lecture_.erase(lecture_.begin());
    return b;
  }

 private:
  enum { ATTENTE_ROM, ADRESSE, ATTENTE_FONCTION } etat_ = ATTENTE_ROM;
  int selection_ = -1;
  std::vector<std::uint8_t> adr_;
  std::vector<std::uint8_t> lecture_;
};

void test_crc8_vecteur_note_an27() {
  const std::uint8_t rom[7] = {0x02, 0x1C, 0xB8, 0x01, 0x00, 0x00, 0x00};
  TEST_ASSERT_EQUAL_HEX8(0xA2, crc8Maxim(rom, 7));
}

void test_adresse_valide_famille_et_crc() {
  TEST_ASSERT_TRUE(adresseDs18b20Valide(adresse(3)));
  AdresseOneWire mauvaiseFamille = adresse(3);
  mauvaiseFamille.o[0] = 0x10;
  mauvaiseFamille.o[7] = crcRef(mauvaiseFamille.o, 7);
  TEST_ASSERT_FALSE(adresseDs18b20Valide(mauvaiseFamille));
  AdresseOneWire mauvaisCrc = adresse(3);
  mauvaisCrc.o[7] ^= 0xFF;
  TEST_ASSERT_FALSE(adresseDs18b20Valide(mauvaisCrc));
}

void test_conversion_lancee_sur_tout_le_bus() {
  FauxOneWire f;
  f.sondes.push_back({adresse(1), 0x0191, false});
  Ds18b20Bus b(f);
  TEST_ASSERT_TRUE(b.lancerConversion());
  TEST_ASSERT_EQUAL_INT(1, f.conversions);
}

void test_conversion_sans_sonde_signalee() {
  FauxOneWire f;
  Ds18b20Bus b(f);
  TEST_ASSERT_FALSE(b.lancerConversion());
}

// Tableau 1 de la fiche technique.
void test_temperatures_du_tableau_de_la_fiche() {
  const struct { std::int16_t brut; float t; } cas[] = {
      {0x07D0, 125.0f}, {0x0191, 25.0625f}, {static_cast<std::int16_t>(0xFF5E), -10.125f}, {static_cast<std::int16_t>(0xFC90), -55.0f}};
  for (const auto& c : cas) {
    FauxOneWire f;
    f.sondes.push_back({adresse(1), c.brut, false});
    Ds18b20Bus b(f);
    const Mesure m = b.lire(adresse(1));
    TEST_ASSERT_TRUE(m.estValide());
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, c.t, m.valeur);
  }
}

void test_chaque_sonde_lue_par_son_adresse() {
  FauxOneWire f;
  f.sondes.push_back({adresse(1), 0x0191, false});                                  // 25,0625
  f.sondes.push_back({adresse(2), static_cast<std::int16_t>(0xFEE0), false});      // -18,0
  Ds18b20Bus b(f);
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, -18.0f, b.lire(adresse(2)).valeur);
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, 25.0625f, b.lire(adresse(1)).valeur);
}

void test_sonde_absente_invalide_jamais_zero() {
  FauxOneWire f;
  f.sondes.push_back({adresse(1), 0x0191, false});
  Ds18b20Bus b(f);
  const Mesure m = b.lire(adresse(9));  // pas sur le bus : 0xFF partout, CRC faux
  TEST_ASSERT_FALSE(m.estValide());
  TEST_ASSERT_TRUE(std::isnan(m.valeur));
}

void test_crc_du_bloc_faux_invalide() {
  FauxOneWire f;
  f.sondes.push_back({adresse(1), 0x0191, true});
  Ds18b20Bus b(f);
  TEST_ASSERT_FALSE(b.lire(adresse(1)).estValide());
}

void test_valeur_85_de_mise_sous_tension_rejetee() {
  FauxOneWire f;
  f.sondes.push_back({adresse(1), ds18b20::BRUT_MISE_SOUS_TENSION, false});
  Ds18b20Bus b(f);
  TEST_ASSERT_FALSE(b.lire(adresse(1)).estValide());
}

void test_lecture_envoie_match_rom_adresse_puis_read_scratchpad() {
  FauxOneWire f;
  f.sondes.push_back({adresse(1), 0x0191, false});
  Ds18b20Bus b(f);
  b.lire(adresse(1));
  TEST_ASSERT_EQUAL_UINT32(10, f.ecrits.size());
  TEST_ASSERT_EQUAL_HEX8(ds18b20::MATCH_ROM, f.ecrits[0]);
  TEST_ASSERT_EQUAL_HEX8_ARRAY(adresse(1).o, &f.ecrits[1], 8);
  TEST_ASSERT_EQUAL_HEX8(ds18b20::READ_SCRATCHPAD, f.ecrits[9]);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_crc8_vecteur_note_an27);
  RUN_TEST(test_adresse_valide_famille_et_crc);
  RUN_TEST(test_conversion_lancee_sur_tout_le_bus);
  RUN_TEST(test_conversion_sans_sonde_signalee);
  RUN_TEST(test_temperatures_du_tableau_de_la_fiche);
  RUN_TEST(test_chaque_sonde_lue_par_son_adresse);
  RUN_TEST(test_sonde_absente_invalide_jamais_zero);
  RUN_TEST(test_crc_du_bloc_faux_invalide);
  RUN_TEST(test_valeur_85_de_mise_sous_tension_rejetee);
  RUN_TEST(test_lecture_envoie_match_rom_adresse_puis_read_scratchpad);
  return UNITY_END();
}

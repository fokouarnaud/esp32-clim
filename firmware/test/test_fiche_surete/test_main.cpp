// Fiche des 3 coupures de sûreté (US-C1, US-D2, US-H2) : source unique pour l'OLED, la page web
// et le rapport. Elle explique une coupure, elle ne la commande pas.
#include <unity.h>

#include <cstring>
#include <string>

#include "ddf/alertes/signalisation.h"
#include "ddf/modele/modele.h"
#include "ddf/surete/fiche_surete.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const CauseSurete CAUSES[] = {CauseSurete::HP_MAX, CauseSurete::I_MAX, CauseSurete::U_MIN};

void test_une_fiche_complete_par_cause() {
  for (CauseSurete c : CAUSES) {
    const FicheSurete* f = ficheSurete(c);
    TEST_ASSERT_NOT_NULL(f);
    TEST_ASSERT_TRUE(f->cause == c);
    for (const char* champ : {f->code, f->libelle, f->declenchement, f->causes, f->defautsLies, f->action,
                              f->oled, f->conseilOled})
      TEST_ASSERT_TRUE(champ != nullptr && std::strlen(champ) > 0);
  }
  TEST_ASSERT_EQUAL_STRING("HP_MAX", ficheSurete(CauseSurete::HP_MAX)->code);
  TEST_ASSERT_EQUAL_STRING("I_MAX", ficheSurete(CauseSurete::I_MAX)->code);
  TEST_ASSERT_EQUAL_STRING("U_MIN", ficheSurete(CauseSurete::U_MIN)->code);
}

void test_aucune_fiche_sans_cause() { TEST_ASSERT_NULL(ficheSurete(CauseSurete::AUCUNE)); }

// Les textes de l'écran tiennent sur une ligne de 21 caractères, précédés de « COUPURE ».
void test_textes_oled_tiennent_sur_une_ligne() {
  for (CauseSurete c : CAUSES) {
    const FicheSurete* f = ficheSurete(c);
    TEST_ASSERT_TRUE(std::strlen("COUPURE ") + std::strlen(f->oled) <= OLED_COLONNES);
    TEST_ASSERT_TRUE(std::strlen(f->conseilOled) <= OLED_COLONNES);
  }
}

// Chaque défaut lié cité existe dans le catalogue F1..F10.
void test_defauts_lies_existent_au_catalogue() {
  for (CauseSurete c : CAUSES) {
    std::string s = ficheSurete(c)->defautsLies;
    for (std::size_t i = s.find('F'); i != std::string::npos; i = s.find('F', i + 1)) {
      const int n = std::atoi(s.c_str() + i + 1);
      TEST_ASSERT_NOT_NULL_MESSAGE(catalogueDefaut(static_cast<CodeDefaut>(n)), s.c_str());
    }
  }
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_une_fiche_complete_par_cause);
  RUN_TEST(test_aucune_fiche_sans_cause);
  RUN_TEST(test_textes_oled_tiennent_sur_une_ligne);
  RUN_TEST(test_defauts_lies_existent_au_catalogue);
  return UNITY_END();
}

// US-D1 transport — protocole AT SIM800L (numéros factices, aucun vrai numéro).
#include <unity.h>

#include <string>
#include <vector>

#include "ddf/alertes/gsm.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const std::vector<Contact> CONTACTS = {{"Technicien", "+237600000001", 1, true},
                                       {"Ancien", "+237600000009", 2, false}};

void test_numero_e164_valide() {
  TEST_ASSERT_TRUE(numeroValide("+237600000001"));
  TEST_ASSERT_FALSE(numeroValide("237600000001"));      // sans '+'
  TEST_ASSERT_FALSE(numeroValide("+2376"));             // trop court
  TEST_ASSERT_FALSE(numeroValide("+2376000000011234567"));  // trop long
  TEST_ASSERT_FALSE(numeroValide(""));
}

// Sécurité : un numéro piégé ne doit pas pouvoir injecter une commande AT.
void test_numero_avec_caracteres_de_controle_refuse() {
  TEST_ASSERT_FALSE(numeroValide("+237600\"\rATD+33"));
  TEST_ASSERT_FALSE(numeroValide("+23760000000;"));
  TEST_ASSERT_EQUAL_STRING("", atEnvoiSms("+237600\"\rATH").c_str());
  TEST_ASSERT_EQUAL_STRING("", atAppel("+2376000;ATH").c_str());
}

void test_initialisation_mode_texte_et_sms_pousses() {
  const std::vector<std::string> c = atInitialisation();
  TEST_ASSERT_EQUAL_UINT32(4, c.size());
  TEST_ASSERT_EQUAL_STRING("AT\r", c[0].c_str());
  TEST_ASSERT_EQUAL_STRING("ATE0\r", c[1].c_str());
  TEST_ASSERT_EQUAL_STRING("AT+CMGF=1\r", c[2].c_str());
  TEST_ASSERT_EQUAL_STRING("AT+CNMI=2,2,0,0,0\r", c[3].c_str());
}

void test_commandes_sms_appel_raccrocher() {
  TEST_ASSERT_EQUAL_STRING("AT+CMGS=\"+237600000001\"\r", atEnvoiSms("+237600000001").c_str());
  TEST_ASSERT_EQUAL_STRING("ATD+237600000001;\r", atAppel("+237600000001").c_str());
  TEST_ASSERT_EQUAL_STRING("ATH\r", atRaccrocher().c_str());
}

void test_corps_sms_termine_par_ctrl_z_sans_controles_parasites() {
  TEST_ASSERT_EQUAL_STRING("ALERTE F3\x1A", corpsSms("ALERTE F3").c_str());
  TEST_ASSERT_EQUAL_STRING("AB\x1A", corpsSms("A\x1A" "B\x1B").c_str());
}

void test_analyse_d_un_sms_recu() {
  SmsRecu s;
  TEST_ASSERT_TRUE(analyserCmt("+CMT: \"+237600000001\",\"\",\"26/11/27,14:05:09+04\"\r\nOk\r\n", s));
  TEST_ASSERT_EQUAL_STRING("+237600000001", s.numero.c_str());
  TEST_ASSERT_EQUAL_STRING("Ok", s.texte.c_str());
}

void test_autre_trame_ignoree() {
  SmsRecu s;
  TEST_ASSERT_FALSE(analyserCmt("OK\r\n", s));
  TEST_ASSERT_FALSE(analyserCmt("+CMT: incomplet", s));
}

void test_acquittement_seulement_depuis_un_contact_actif() {
  TEST_ASSERT_TRUE(acquittementValide({"+237600000001", "ok"}, CONTACTS));
  TEST_ASSERT_FALSE(acquittementValide({"+237699999999", "OK"}, CONTACTS));  // inconnu
  TEST_ASSERT_FALSE(acquittementValide({"+237600000009", "OK"}, CONTACTS));  // contact inactif
  TEST_ASSERT_FALSE(acquittementValide({"+237600000001", "non"}, CONTACTS));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_numero_e164_valide);
  RUN_TEST(test_numero_avec_caracteres_de_controle_refuse);
  RUN_TEST(test_initialisation_mode_texte_et_sms_pousses);
  RUN_TEST(test_commandes_sms_appel_raccrocher);
  RUN_TEST(test_corps_sms_termine_par_ctrl_z_sans_controles_parasites);
  RUN_TEST(test_analyse_d_un_sms_recu);
  RUN_TEST(test_autre_trame_ignoree);
  RUN_TEST(test_acquittement_seulement_depuis_un_contact_actif);
  return UNITY_END();
}

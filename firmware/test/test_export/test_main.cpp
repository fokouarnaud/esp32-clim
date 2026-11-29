// US-E3 — export CSV filtré par date, composé sur plusieurs fichiers journaliers.
#include <unity.h>

#include <string>
#include <vector>

#include "ddf/journal/export_csv.h"
#include "ddf/journal/journal.h"

using namespace ddf;

void setUp() {}
void tearDown() {}

const long J1_235950 = 1767225590L;  // 2025-12-31T23:59:50Z
const long J2_000000 = 1767225600L;  // 2026-01-01T00:00:00Z

std::string ligne(long t, const char* reste = "normal;1") { return formaterIso8601(t) + ";" + reste + "\n"; }

SourceFichiersMemoire deuxJours() {
  SourceFichiersMemoire s;
  s.ajouter("/log/20251231.csv", enTeteCsv() + ligne(J1_235950 - 10) + ligne(J1_235950));
  s.ajouter("/log/20260101.csv", enTeteCsv() + ligne(J2_000000) + ligne(J2_000000 + 10));
  return s;
}

std::vector<std::string> exporter(const SourceFichiers& s, long debut, long fin, long* n = nullptr) {
  std::vector<std::string> out;
  const long c = exporterCsv(s, debut, fin, [&](const std::string& l) { out.push_back(l); });
  if (n != nullptr) *n = c;
  return out;
}

void test_source_memoire_relit_ligne_par_ligne() {
  SourceFichiersMemoire s;
  s.ajouter("/a.csv", "x\ny\n");
  std::vector<std::string> l;
  TEST_ASSERT_TRUE(s.lire("/a.csv", [&](const std::string& x) { l.push_back(x); }));
  TEST_ASSERT_EQUAL_UINT32(2, l.size());
  TEST_ASSERT_EQUAL_STRING("y\n", l[1].c_str());
  TEST_ASSERT_FALSE(s.lire("/absent.csv", [&](const std::string&) {}));
}

void test_export_a_cheval_sur_minuit_un_seul_en_tete() {
  long n = 0;
  const std::vector<std::string> out = exporter(deuxJours(), J1_235950, J2_000000, &n);
  TEST_ASSERT_EQUAL_INT32(2, n);
  TEST_ASSERT_EQUAL_STRING(enTeteCsv().c_str(), out[0].c_str());
  TEST_ASSERT_EQUAL_UINT32(3, out.size());
  TEST_ASSERT_EQUAL_STRING(ligne(J1_235950).c_str(), out[1].c_str());
  TEST_ASSERT_EQUAL_STRING(ligne(J2_000000).c_str(), out[2].c_str());
}

void test_jour_manquant_ignore() {
  SourceFichiersMemoire s;
  s.ajouter("/log/20260101.csv", enTeteCsv() + ligne(J2_000000));
  long n = 0;
  exporter(s, J1_235950 - 86400, J2_000000 + 86400, &n);
  TEST_ASSERT_EQUAL_INT32(1, n);
}

void test_intervalle_vide_donne_seulement_l_en_tete() {
  long n = 0;
  const std::vector<std::string> out = exporter(deuxJours(), J2_000000 + 3600, J2_000000 + 7200, &n);
  TEST_ASSERT_EQUAL_INT32(0, n);
  TEST_ASSERT_EQUAL_UINT32(1, out.size());
}

void test_intervalle_inverse_rien() {
  long n = 0;
  const std::vector<std::string> out = exporter(deuxJours(), J2_000000, J1_235950, &n);
  TEST_ASSERT_EQUAL_INT32(0, n);
  TEST_ASSERT_EQUAL_UINT32(0, out.size());
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_source_memoire_relit_ligne_par_ligne);
  RUN_TEST(test_export_a_cheval_sur_minuit_un_seul_en_tete);
  RUN_TEST(test_jour_manquant_ignore);
  RUN_TEST(test_intervalle_vide_donne_seulement_l_en_tete);
  RUN_TEST(test_intervalle_inverse_rien);
  return UNITY_END();
}

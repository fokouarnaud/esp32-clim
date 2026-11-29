#include "ddf/modele/parametres.h"

#include <cmath>
#include <cstring>

namespace ddf {

namespace {

long entier(float v) { return static_cast<long>(std::lround(v)); }

}  // namespace

TableParametres::TableParametres() : p_{} { reinitialiser(); }

void TableParametres::reinitialiser() {
  // Valeurs par défaut lues dans les structures : une seule source de vérité.
  const ParametresDiagnostic d;
  const ParametresSurete s;
  const ParametresAlertes a;
  //            clé                        valeur  min      max       défaut
  const Parametre table[N] = {
      {"k_sigma", d.kSigma, 1.0f, 6.0f, d.kSigma},
      {"seuil_score", d.seuilScore, 0.5f, 1.0f, d.seuilScore},
      {"persistance_cycles", static_cast<float>(d.persistanceCycles), 3.0f, 180.0f,
       static_cast<float>(d.persistanceCycles)},
      {"inhibition_demarrage_s", static_cast<float>(d.inhibitionDemarrageS), 60.0f, 1800.0f,
       static_cast<float>(d.inhibitionDemarrageS)},
      {"egouttage_s", static_cast<float>(d.egouttageS), 0.0f, 1800.0f,
       static_cast<float>(d.egouttageS)},
      {"porte_max_s", static_cast<float>(d.porteMaxS), 60.0f, 1800.0f,
       static_cast<float>(d.porteMaxS)},
      {"hp_max_bar", s.hpMaxBar, 10.0f, 28.0f, s.hpMaxBar},  // 10 : R134a (~14,6 bar)
      {"i_max_a", s.iMaxA, 1.0f, 20.0f, s.iMaxA},
      {"u_min_v", s.uMinV, 150.0f, 210.0f, s.uMinV},
      {"confirmation_surete_s", static_cast<float>(s.confirmationS), 1.0f, 60.0f,
       static_cast<float>(s.confirmationS)},
      {"anti_court_cycle_s", static_cast<float>(s.antiCourtCycleS), 300.0f, 1800.0f,
       static_cast<float>(s.antiCourtCycleS)},
      {"max_coupures_heure", static_cast<float>(s.maxCoupuresParHeure), 1.0f, 5.0f,
       static_cast<float>(s.maxCoupuresParHeure)},
      {"delai_appel_s", static_cast<float>(a.delaiAppelS), 60.0f, 3600.0f,
       static_cast<float>(a.delaiAppelS)},
      {"intervalle_rappel_s", static_cast<float>(a.intervalleRappelS), 3600.0f, 86400.0f,
       static_cast<float>(a.intervalleRappelS)},
  };
  for (std::size_t i = 0; i < N; ++i) p_[i] = table[i];
}

std::size_t TableParametres::taille() const { return N; }

const Parametre& TableParametres::parametre(std::size_t i) const { return p_[i < N ? i : 0]; }

int TableParametres::indice(const char* cle) const {
  if (cle == nullptr) return -1;
  for (std::size_t i = 0; i < N; ++i)
    if (std::strcmp(p_[i].cle, cle) == 0) return static_cast<int>(i);
  return -1;
}

const Parametre* TableParametres::trouver(const char* cle) const {
  const int i = indice(cle);
  return i < 0 ? nullptr : &p_[i];
}

bool TableParametres::modifier(const char* cle, float valeur) {
  const int i = indice(cle);
  return i >= 0 && modifierParametre(p_[i], valeur);
}

float TableParametres::valeur(const char* cle) const { return trouver(cle)->valeur; }

ParametresDiagnostic TableParametres::diagnostic() const {
  ParametresDiagnostic d;
  d.kSigma = valeur("k_sigma");
  d.seuilScore = valeur("seuil_score");
  d.persistanceCycles = static_cast<int>(entier(valeur("persistance_cycles")));
  d.inhibitionDemarrageS = entier(valeur("inhibition_demarrage_s"));
  d.egouttageS = entier(valeur("egouttage_s"));
  d.porteMaxS = entier(valeur("porte_max_s"));
  return d;
}

ParametresSurete TableParametres::surete() const {
  ParametresSurete s;
  s.hpMaxBar = valeur("hp_max_bar");
  s.iMaxA = valeur("i_max_a");
  s.uMinV = valeur("u_min_v");
  s.confirmationS = entier(valeur("confirmation_surete_s"));
  s.antiCourtCycleS = entier(valeur("anti_court_cycle_s"));
  s.maxCoupuresParHeure = static_cast<int>(entier(valeur("max_coupures_heure")));
  return s;
}

ParametresAlertes TableParametres::alertes() const {
  ParametresAlertes a;
  a.delaiAppelS = entier(valeur("delai_appel_s"));
  a.intervalleRappelS = entier(valeur("intervalle_rappel_s"));
  return a;
}

}  // namespace ddf

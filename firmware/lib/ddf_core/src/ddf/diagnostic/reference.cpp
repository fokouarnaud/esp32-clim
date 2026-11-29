#include "ddf/diagnostic/reference.h"

#include <cmath>

namespace ddf {

namespace {
constexpr double RATIO_VALIDES_MIN = 0.8;
}

VecteurGrandeurs extraireGrandeurs(const Echantillon& e, const GrandeursDerivees& d) {
  VecteurGrandeurs v;
  v[Grandeur::BP] = d.tsatEvap;
  v[Grandeur::HP] = d.tsatCond;
  v[Grandeur::SH] = d.surchauffe;
  v[Grandeur::SC] = d.sousRefroid;
  v[Grandeur::APP_CD] = d.approcheCond;
  v[Grandeur::DT_REF] = d.dtRefoulement;
  v[Grandeur::I_CMP] = d.iCmpNorm;
  v[Grandeur::I_VEV] = e.m(CodeVoie::I_VEV);
  v[Grandeur::T_AMB] = e.m(CodeVoie::T_AMB);
  v[Grandeur::U_SEC] = e.m(CodeVoie::U_SEC);
  return v;
}

ReferenceSaine referenceParDefaut() {
  // Ordres de grandeur pour une enceinte négative R404A à capillaire, condenseur
  // à air en climat chaud. À remplacer par l'apprentissage sur site (US-B1).
  ReferenceSaine r{};
  r.estParDefaut = true;
  const StatGrandeur s[NB_GRANDEURS] = {
      {-30.0f, 2.0f, 0},   // BP : Tsat évap
      {42.0f, 3.0f, 0},    // HP : Tsat cond
      {8.0f, 2.0f, 0},     // SH
      {4.0f, 1.5f, 0},     // SC
      {12.0f, 2.0f, 0},    // approche condenseur
      {45.0f, 5.0f, 0},    // dT refoulement
      {1.0f, 0.1f, 0},     // I compresseur normalisé
      {0.3f, 0.05f, 0},    // I ventilateur évap (A)
      {-18.0f, 1.5f, 0},   // T enceinte
      {220.0f, 10.0f, 0},  // U secteur
  };
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) r.g[i] = s[i];
  return r;
}

ApprentissageReference::ApprentissageReference(long dureeMinS)
    : dureeMinS_(dureeMinS), vide_(true), debut_(0), fin_(0), defautVu_(false), nStables_(0),
      nValides_{}, moyenne_{}, m2_{} {}

void ApprentissageReference::ajouter(long ts, const VecteurGrandeurs& x, bool regimeStable,
                                     bool defautActif) {
  if (vide_) {
    debut_ = fin_ = ts;
    vide_ = false;
  }
  if (ts < debut_) debut_ = ts;
  if (ts > fin_) fin_ = ts;
  if (defautActif) defautVu_ = true;
  if (!regimeStable) return;
  ++nStables_;
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) {
    if (!x.v[i].estValide()) continue;
    const unsigned long n = ++nValides_[i];
    const double delta = x.v[i].valeur - moyenne_[i];
    moyenne_[i] += delta / static_cast<double>(n);
    m2_[i] += delta * (x.v[i].valeur - moyenne_[i]);
  }
}

ResultatApprentissage ApprentissageReference::terminer(ReferenceSaine& sortie) const {
  if (defautVu_) return ResultatApprentissage::REFUSE_DEFAUT_ACTIF;
  if (fin_ - debut_ < dureeMinS_ || nStables_ < 2)
    return ResultatApprentissage::REFUSE_DUREE_INSUFFISANTE;
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) {
    const double ratio = static_cast<double>(nValides_[i]) / static_cast<double>(nStables_);
    if (ratio < RATIO_VALIDES_MIN || nValides_[i] < 2)
      return ResultatApprentissage::REFUSE_DONNEES_INVALIDES;
  }
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i) {
    sortie.g[i].moyenne = static_cast<float>(moyenne_[i]);
    sortie.g[i].ecartType =
        static_cast<float>(std::sqrt(m2_[i] / static_cast<double>(nValides_[i] - 1)));
    sortie.g[i].n = nValides_[i];
  }
  sortie.estParDefaut = false;
  sortie.debut = debut_;
  sortie.fin = fin_;
  return ResultatApprentissage::ACCEPTE;
}

}  // namespace ddf

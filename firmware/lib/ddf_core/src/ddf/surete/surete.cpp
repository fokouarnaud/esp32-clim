#include "ddf/surete/surete.h"

namespace ddf {

namespace {
constexpr long UNE_HEURE_S = 3600;
constexpr int TAILLE_HISTORIQUE = 8;
}  // namespace

GestionSurete::GestionSurete(const ParametresSurete& p)
    : p_(p), bypassWeb_(false), conditionPrec_(CauseSurete::AUCUNE), debutCondition_(0),
      coupe_(false), causeCoupure_(CauseSurete::AUCUNE), instantCoupure_(0), verrouille_(false),
      historique_{}, nbHistorique_(0) {}

CauseSurete GestionSurete::conditionActive(const Mesure& pHp, const Mesure& iCmp,
                                           const Mesure& uSec) const {
  if (pHp.estValide() && pHp.valeur > p_.hpMaxBar) return CauseSurete::HP_MAX;
  if (iCmp.estValide() && iCmp.valeur > p_.iMaxA) return CauseSurete::I_MAX;
  if (uSec.estValide() && uSec.valeur < p_.uMinV) return CauseSurete::U_MIN;
  return CauseSurete::AUCUNE;
}

EtatSurete GestionSurete::evaluer(long t, const Mesure& pHp, const Mesure& iCmp,
                                  const Mesure& uSec, bool bypassPhysique) {
  const CauseSurete cond = conditionActive(pHp, iCmp, uSec);
  if (cond != conditionPrec_) debutCondition_ = t;
  conditionPrec_ = cond;
  const bool confirmee = cond != CauseSurete::AUCUNE && t - debutCondition_ >= p_.confirmationS;

  if (confirmee && !coupe_) {
    coupe_ = true;
    causeCoupure_ = cond;
    instantCoupure_ = t;
    historique_[nbHistorique_ % TAILLE_HISTORIQUE] = t;
    ++nbHistorique_;
    int recentes = 0;
    const int n = nbHistorique_ < TAILLE_HISTORIQUE ? nbHistorique_ : TAILLE_HISTORIQUE;
    for (int k = 0; k < n; ++k)
      if (t - historique_[k] < UNE_HEURE_S) ++recentes;
    if (recentes >= p_.maxCoupuresParHeure) verrouille_ = true;
  }

  if (coupe_ && !verrouille_ && cond == CauseSurete::AUCUNE &&
      t - instantCoupure_ >= p_.antiCourtCycleS) {
    coupe_ = false;
    causeCoupure_ = CauseSurete::AUCUNE;
  }

  const bool bypass = bypassPhysique || bypassWeb_;
  return EtatSurete{coupe_ && !bypass, causeCoupure_, verrouille_, bypass};
}

void GestionSurete::definirBypassWeb(bool actif) { bypassWeb_ = actif; }

void GestionSurete::reamorcerManuel() {
  verrouille_ = false;
  nbHistorique_ = 0;
}

}  // namespace ddf

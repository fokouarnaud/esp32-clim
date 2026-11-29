#include "ddf/journal/surveillance_sd.h"

namespace ddf {

SurveillanceSd::SurveillanceSd(const ParametresSd& p)
    : p_(p), echecs_(0), dernierFlush_(0), flushFait_(false) {}

EtatJournalSd SurveillanceSd::evaluer(bool carteDetectee, std::uint64_t octetsLibres, bool ecritureOk) {
  if (!carteDetectee) {
    echecs_ = 0;
    return EtatJournalSd{true, CauseAlarmeSd::CARTE_ABSENTE, false};
  }
  if (octetsLibres < p_.octetsLibresMin) return EtatJournalSd{true, CauseAlarmeSd::CARTE_PLEINE, false};
  echecs_ = ecritureOk ? 0 : echecs_ + 1;
  if (echecs_ >= p_.echecsConsecutifsMax) return EtatJournalSd{true, CauseAlarmeSd::ECRITURE_KO, true};
  return EtatJournalSd{false, CauseAlarmeSd::AUCUNE, true};
}

bool SurveillanceSd::flushDu(long t) {
  if (flushFait_ && t - dernierFlush_ < p_.intervalleFlushS) return false;
  flushFait_ = true;
  dernierFlush_ = t;
  return true;
}

}  // namespace ddf

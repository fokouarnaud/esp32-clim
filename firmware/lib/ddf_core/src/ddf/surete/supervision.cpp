#include "ddf/surete/supervision.h"

namespace ddf {

bool niveauBrocheRelais(bool couperCompresseur, LogiqueRelais logique) {
  const bool exciter = couperCompresseur;
  return logique == LogiqueRelais::ACTIF_HAUT ? exciter : !exciter;
}

bool niveauBrocheAuDemarrage(LogiqueRelais logique) { return niveauBrocheRelais(false, logique); }

SuperviseurTaches::SuperviseurTaches(long delaiMaxMs)
    : delaiMaxMs_(delaiMaxMs), nb_(0), noms_{}, dernierSignal_{}, signale_{} {}

int SuperviseurTaches::enregistrer(const char* nom) {
  if (nb_ >= NB_TACHES_MAX) return -1;
  noms_[nb_] = nom;
  signale_[nb_] = false;
  return nb_++;
}

void SuperviseurTaches::signalerVivante(int id, long tMs) {
  if (id < 0 || id >= nb_) return;
  dernierSignal_[id] = tMs;
  signale_[id] = true;
}

const char* SuperviseurTaches::tacheEnDefaut(long tMs) const {
  for (int i = 0; i < nb_; ++i)
    if (!signale_[i] || tMs - dernierSignal_[i] > delaiMaxMs_) return noms_[i];
  return nullptr;
}

bool SuperviseurTaches::rafraichirWatchdog(long tMs) const { return tacheEnDefaut(tMs) == nullptr; }

}  // namespace ddf

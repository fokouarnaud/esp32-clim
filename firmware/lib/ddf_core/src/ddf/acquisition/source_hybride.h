// Source hybride (simulation avec capteurs câblés, US-G1/G3) : chaque voie vient soit des
// capteurs (pilotes réels, composants Velxio), soit d'une source de repli (scénario).
#pragma once

#include "ddf/controleur.h"

namespace ddf {

class SourceHybride : public SourceMesures {
 public:
  SourceHybride(SourceMesures& capteurs, SourceMesures& repli);

  void utiliserCapteur(CodeVoie v, bool oui);
  bool viaCapteur(CodeVoie v) const;

  Echantillon lire(long t) override;  // les deux sources sont lues une fois par cycle

 private:
  SourceMesures& capteurs_;
  SourceMesures& repli_;
  bool viaCapteur_[NB_VOIES];
};

}  // namespace ddf

#include "ddf/acquisition/source_hybride.h"

namespace ddf {

SourceHybride::SourceHybride(SourceMesures& capteurs, SourceMesures& repli)
    : capteurs_(capteurs), repli_(repli), viaCapteur_{} {}

void SourceHybride::utiliserCapteur(CodeVoie v, bool oui) {
  const std::size_t i = static_cast<std::size_t>(v);
  if (i < NB_VOIES) viaCapteur_[i] = oui;
}

bool SourceHybride::viaCapteur(CodeVoie v) const {
  const std::size_t i = static_cast<std::size_t>(v);
  return i < NB_VOIES && viaCapteur_[i];
}

Echantillon SourceHybride::lire(long t) {
  const Echantillon c = capteurs_.lire(t);
  Echantillon e = repli_.lire(t);
  for (std::size_t i = 0; i < NB_VOIES; ++i)
    if (viaCapteur_[i]) e.mesures[i] = c.mesures[i];
  e.ts = t;
  return e;
}

}  // namespace ddf

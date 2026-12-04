#include "ddf/acquisition/tor.h"

namespace ddf {

EsTor::EsTor(BrochesNumeriques& broches, const BrochageTor& b) : broches_(broches), b_(b) {}

void EsTor::appliquerSorties(bool buzzer, bool voyant) {
  broches_.ecrire(b_.buzzer, buzzer);
  broches_.ecrire(b_.voyant, voyant);
}

EntreesTor EsTor::lireEntrees() {
  // Opto PC817 : 0 = passant. Lecture au tirage bas puis haut (on finit au tirage haut).
  const bool bas = broches_.lireAvecTirage(b_.degivrage, false);
  const bool haut = broches_.lireAvecTirage(b_.degivrage, true);
  return EntreesTor{!haut, bas == haut};
}

}  // namespace ddf

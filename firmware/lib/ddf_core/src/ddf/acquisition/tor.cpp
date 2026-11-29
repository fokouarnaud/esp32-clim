#include "ddf/acquisition/tor.h"

namespace ddf {

EsTor::EsTor(BrochesNumeriques& broches, const BrochageTor& b) : broches_(broches), b_(b) {}

void EsTor::appliquerSorties(bool buzzer, bool voyant) {
  broches_.ecrire(b_.buzzer, buzzer);
  broches_.ecrire(b_.voyant, voyant);
}

EntreesTor EsTor::lireEntrees() {
  // ILS vers GND avec tirage haut : 1 = porte ouverte ou fil coupé. Opto PC817 : 0 = passant.
  return EntreesTor{broches_.lire(b_.porte), !broches_.lire(b_.degivrage)};
}

}  // namespace ddf

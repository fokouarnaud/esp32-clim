#include "ddf/journal/tampon_sd.h"

namespace ddf {

TamponLignes::TamponLignes(std::size_t capacite) : capacite_(capacite == 0 ? 1 : capacite), perdues_(0) {}

void TamponLignes::ajouter(const std::string& ligne) {
  if (lignes_.size() >= capacite_) {
    lignes_.pop_front();
    ++perdues_;
  }
  lignes_.push_back(ligne);
}

std::size_t TamponLignes::vider(const std::function<bool(const std::string&)>& ecrire) {
  std::size_t n = 0;
  while (!lignes_.empty() && ecrire(lignes_.front())) {
    lignes_.pop_front();
    ++n;
  }
  return n;
}

std::size_t tailleApresReparation(const std::string& contenu) {
  const std::size_t dernier = contenu.rfind('\n');
  return dernier == std::string::npos ? 0 : dernier + 1;
}

bool besoinEnTete(bool fichierExiste, std::size_t taille) { return !fichierExiste || taille == 0; }

}  // namespace ddf

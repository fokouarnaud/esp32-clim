// Fiabilité du journal microSD — US-F1 CA1 (aucune ligne perdue hors coupure) et CA2
// (reprise sans corruption après coupure secteur).
#pragma once

#include <cstddef>
#include <deque>
#include <functional>
#include <string>

namespace ddf {

// Lignes en attente en RAM quand l'écriture SD échoue ; rejouées dans l'ordre au retour.
class TamponLignes {
 public:
  explicit TamponLignes(std::size_t capacite = 360);  // 1 h à 10 s par ligne

  void ajouter(const std::string& ligne);  // si plein : la plus ancienne est perdue (comptée)

  // Écrit dans l'ordre jusqu'au premier échec ; les lignes non écrites restent en attente.
  std::size_t vider(const std::function<bool(const std::string&)>& ecrire);

  std::size_t enAttente() const { return lignes_.size(); }
  unsigned long perdues() const { return perdues_; }

 private:
  std::size_t capacite_;
  std::deque<std::string> lignes_;
  unsigned long perdues_;
};

// Au démarrage : taille à laquelle tronquer le fichier du jour pour retirer une ligne
// incomplète (coupure pendant l'écriture). `contenu` = contenu du fichier.
std::size_t tailleApresReparation(const std::string& contenu);

// En-tête à écrire si le fichier du jour n'existe pas ou est vide.
bool besoinEnTete(bool fichierExiste, std::size_t taille);

}  // namespace ddf

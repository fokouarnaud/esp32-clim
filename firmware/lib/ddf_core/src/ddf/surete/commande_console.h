// Commandes tapées sur la console USB (accès physique au coffret = sur place) — US-C1 CA3, US-D2.
// Dans velxio.dev, c'est le champ « Send » du moniteur série (la page web n'y est pas consultable).
#pragma once

#include <string>

namespace ddf {

enum class CommandeConsole : unsigned char {
  AUCUNE,
  REARMER,  // lève le verrouillage de sûreté (la sûreté reste maître : HP excessive = coupé)
  SILENCE,  // fait taire le buzzer 30 min
};

// Une ligne complète ; casse et espaces de bord ignorés ; tout autre texte -> AUCUNE.
CommandeConsole lireCommandeConsole(const std::string& ligne);

}  // namespace ddf

#include "ddf/surete/commande_console.h"

#include <cctype>

namespace ddf {

CommandeConsole lireCommandeConsole(const std::string& ligne) {
  std::size_t d = 0, f = ligne.size();
  while (d < f && std::isspace(static_cast<unsigned char>(ligne[d]))) ++d;
  while (f > d && std::isspace(static_cast<unsigned char>(ligne[f - 1]))) --f;
  std::string mot;
  for (std::size_t i = d; i < f; ++i) mot += static_cast<char>(std::toupper(static_cast<unsigned char>(ligne[i])));
  if (mot == "REARMER") return CommandeConsole::REARMER;
  if (mot == "SILENCE") return CommandeConsole::SILENCE;
  return CommandeConsole::AUCUNE;
}

}  // namespace ddf

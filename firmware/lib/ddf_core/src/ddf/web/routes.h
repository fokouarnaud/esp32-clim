// Logique du serveur web local — US-E1/E2/E3/E4 : routes, droits, paramètres de requête,
// cadence WebSocket. Le pilote `real` (ESPAsyncWebServer) ne fait que déléguer ici.
#pragma once

#include <string>

#include "ddf/web/auth.h"

namespace ddf {

enum class Methode : unsigned char { GET, POST };

struct Route {
  Methode methode;
  const char* chemin;
  ActionWeb action;  // droit requis
};

// nullptr si le chemin est inconnu. `methodeConnue` = le chemin existe avec une autre méthode.
const Route* trouverRoute(Methode m, const std::string& chemin, bool* methodeConnue = nullptr);

// 200, 401, 403, 404 (chemin inconnu) ou 405 (méthode non permise).
int controlerAcces(Methode m, const std::string& chemin, bool sessionValide, Role role);

// Lit un entier dans une chaîne de requête "debut=1767225600&fin=1767312000".
bool lireEntierRequete(const std::string& requete, const char* nom, long& valeur);

// US-E2 : diffusion WebSocket au plus toutes les `intervalleMs`, immédiate si l'état change.
class DiffuseurWebSocket {
 public:
  explicit DiffuseurWebSocket(long intervalleMs = 1000) : intervalleMs_(intervalleMs) {}
  bool doitDiffuser(long tMs, bool changementEtat);

 private:
  long intervalleMs_;
  bool premier_ = true;
  long dernier_ = 0;
};

}  // namespace ddf

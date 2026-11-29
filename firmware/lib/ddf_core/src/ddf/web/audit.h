// Entité JournalAudit (PRD-4) : toute écriture admin est tracée, acceptée ou refusée.
// US-E4 (autorisations) + US-B4 (réglages) : point d'entrée unique pour modifier un paramètre.
#pragma once

#include <string>
#include <vector>

#include "ddf/web/auth.h"
#include "ddf/modele/parametres.h"

namespace ddf {

struct EntreeAudit {
  long ts;
  std::string login;  // "-" si aucune session
  ActionWeb action;
  std::string cible;  // clé du paramètre, etc.
  float ancienne;
  float nouvelle;
  int resultat;  // 200 accepté, 400 valeur refusée, 401 sans session, 403 droit insuffisant
};

class JournalAudit {
 public:
  explicit JournalAudit(std::size_t capacite = 100);
  void enregistrer(const EntreeAudit& e);
  std::vector<EntreeAudit> entrees() const;  // de la plus ancienne à la plus récente
  static std::string ligneCsv(const EntreeAudit& e);

 private:
  std::size_t capacite_;
  std::vector<EntreeAudit> e_;
};

// Vérifie l'autorisation, applique (bornes) et journalise. Retourne le code HTTP.
int modifierParametreAudite(TableParametres& t, JournalAudit& j, long ts, const Utilisateur* u,
                            bool sessionValide, const char* cle, float valeur);

}  // namespace ddf

// Historique des alarmes et export CSV filtré par date — US-E3 (AGENTS.md, PRD-4).
#pragma once

#include <string>
#include <vector>

#include "ddf/diagnostic/diagnostic.h"

namespace ddf {

// Entité Alarme (PRD-4), vue historique d'un diagnostic confirmé.
struct EntreeAlarme {
  long debut;
  long fin;  // 0 tant que l'alarme est en cours
  CodeDefaut defaut;
  bool acquittee;
  long acquitteeLe;
};

class HistoriqueAlarmes {
 public:
  explicit HistoriqueAlarmes(std::size_t capacite = 50);

  // Ouvre une entrée à chaque nouveau défaut confirmé, la ferme quand il disparaît.
  void traiter(long t, const SortieDiagnostic& diag);
  void acquitter(long t);  // l'alarme en cours

  std::vector<EntreeAlarme> entrees() const;  // de la plus ancienne à la plus récente

  // Contenu de /log/alarms.csv : en-tête + une ligne par entrée.
  std::string versCsv() const;

 private:
  std::size_t capacite_;
  std::vector<EntreeAlarme> tampon_;  // circulaire
  std::size_t prochain_;
  bool enCours_;
  std::size_t indexEnCours_;
};

// "2026-11-27T14:05:09Z" -> secondes UTC ; -1 si le texte n'est pas une date valide.
long lireIso8601(const std::string& texte);

// Fichiers journaliers couvrant [debut, fin], dans l'ordre.
std::vector<std::string> fichiersEntre(long debut, long fin);

// true si la ligne de données CSV est horodatée dans [debut, fin] (en-têtes exclus).
bool ligneDansIntervalle(const std::string& ligne, long debut, long fin);

}  // namespace ddf

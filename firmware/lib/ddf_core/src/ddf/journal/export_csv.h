// Export CSV filtré par date — US-E3 (AGENTS.md, PRD-3).
// Lit les fichiers journaliers via une interface (SD en `real`, mémoire en test/`sim`)
// et écrit l'export au fil de l'eau : jamais tout en RAM sur l'ESP32.
#pragma once

#include <functional>
#include <map>
#include <string>

namespace ddf {

class SourceFichiers {
 public:
  virtual ~SourceFichiers() = default;
  // Appelle `ligne` pour chaque ligne du fichier ; false si le fichier n'existe pas.
  virtual bool lire(const std::string& chemin, const std::function<void(const std::string&)>& ligne) const = 0;
};

class SourceFichiersMemoire : public SourceFichiers {
 public:
  void ajouter(const std::string& chemin, const std::string& contenu);
  bool lire(const std::string& chemin, const std::function<void(const std::string&)>& ligne) const override;

 private:
  std::map<std::string, std::string> fichiers_;
};

// Écrit l'en-tête courant puis les lignes horodatées dans [debut, fin], dans l'ordre des jours.
// Retourne le nombre de lignes de données exportées.
long exporterCsv(const SourceFichiers& source, long debut, long fin,
                 const std::function<void(const std::string&)>& sortie);

}  // namespace ddf

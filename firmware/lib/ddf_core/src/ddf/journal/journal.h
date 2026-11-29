// Journalisation CSV et étiquetage du dataset — US-F1, US-F2 (AGENTS.md, PRD-4).
// Ce module produit le texte ; l'écriture sur microSD est faite par la HAL.
#pragma once

#include <string>

#include "ddf/modele/modele.h"
#include "ddf/modele/thermo.h"

namespace ddf {

constexpr int VERSION_FORMAT_CSV = 1;

// "2026-11-27T14:05:09Z" à partir de secondes UTC depuis 1970.
std::string formaterIso8601(long epochUtc);

// "/log/AAAAMMJJ.csv" : un fichier par jour UTC.
std::string nomFichierJour(long epochUtc);

// Ligne de version + ligne des colonnes du PRD-4, chacune terminée par '\n'.
std::string enTeteCsv();

enum class ModeEchantillon : unsigned char {
  NORMAL, DEMARRAGE, DEGIVRAGE, PORTE, BYPASS, APPRENTISSAGE
};
const char* modeTexte(ModeEchantillon m);

// Une ligne terminée par '\n'. Mesure non OK -> champ vide (jamais 0).
// qualite_flags : un caractère par voie dans l'ordre de CodeVoie ('O' ok, 'I' invalide, 'H' hors plage).
std::string ligneCsv(const Echantillon& e, ModeEchantillon mode, bool compresseurOn,
                     const GrandeursDerivees& g, CodeDefaut defautActif,
                     const std::string& etiquette);

// Entité Etiquette (PRD-4) — US-F2.
class GestionEtiquettes {
 public:
  // Classes admises : normal, degivrage, F1…F10, maintenance.
  static bool classeValide(const std::string& classe);

  // Refusé si la classe est invalide ou si une étiquette est déjà ouverte.
  bool demarrer(long t, const std::string& classe, const std::string& auteur);
  bool terminer(long t);

  // Classe à recopier dans la ligne CSV courante ("" si aucune).
  std::string etiquetteActive() const;
  long debut() const { return debut_; }
  long fin() const { return fin_; }

 private:
  bool ouverte_ = false;
  std::string classe_;
  std::string auteur_;
  long debut_ = 0;
  long fin_ = 0;
};

}  // namespace ddf

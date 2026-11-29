#include "ddf/journal/export_csv.h"

#include "ddf/journal/historique.h"
#include "ddf/journal/journal.h"

namespace ddf {

void SourceFichiersMemoire::ajouter(const std::string& chemin, const std::string& contenu) {
  fichiers_[chemin] = contenu;
}

bool SourceFichiersMemoire::lire(const std::string& chemin,
                                 const std::function<void(const std::string&)>& ligne) const {
  const auto it = fichiers_.find(chemin);
  if (it == fichiers_.end()) return false;
  std::string courante;
  for (char c : it->second) {
    courante.push_back(c);
    if (c == '\n') {
      ligne(courante);
      courante.clear();
    }
  }
  if (!courante.empty()) ligne(courante);
  return true;
}

long exporterCsv(const SourceFichiers& source, long debut, long fin,
                 const std::function<void(const std::string&)>& sortie) {
  if (fin < debut) return 0;
  sortie(enTeteCsv());
  long n = 0;
  for (const std::string& f : fichiersEntre(debut, fin)) {
    source.lire(f, [&](const std::string& l) {
      if (ligneDansIntervalle(l, debut, fin)) {
        sortie(l);
        ++n;
      }
    });
  }
  return n;
}

}  // namespace ddf

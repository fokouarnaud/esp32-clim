#include "ddf/journal/historique.h"

#include <cctype>

#include "ddf/journal/journal.h"

namespace ddf {

namespace {

constexpr long JOUR_S = 86400L;

// Inverse de « civil_from_days » (H. Hinnant).
long joursDepuisEpoch(long y, long m, long d) {
  y -= m <= 2 ? 1 : 0;
  const long ere = (y >= 0 ? y : y - 399) / 400;
  const long yoe = y - ere * 400;
  const long doy = (153 * (m > 2 ? m - 3 : m + 9) + 2) / 5 + d - 1;
  const long doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return ere * 146097 + doe - 719468;
}

bool chiffres(const std::string& s, std::size_t debut, std::size_t n, long& valeur) {
  valeur = 0;
  for (std::size_t i = debut; i < debut + n; ++i) {
    if (i >= s.size() || !std::isdigit(static_cast<unsigned char>(s[i]))) return false;
    valeur = valeur * 10 + (s[i] - '0');
  }
  return true;
}

}  // namespace

HistoriqueAlarmes::HistoriqueAlarmes(std::size_t capacite)
    : capacite_(capacite == 0 ? 1 : capacite), prochain_(0), enCours_(false), indexEnCours_(0) {}

void HistoriqueAlarmes::traiter(long t, const SortieDiagnostic& diag) {
  if (diag.etat == EtatDiagnostic::INHIBE || diag.etat == EtatDiagnostic::SUSPECT) return;
  const CodeDefaut actif =
      diag.etat == EtatDiagnostic::CONFIRME ? diag.defaut : CodeDefaut::AUCUN;
  if (enCours_ && tampon_[indexEnCours_].defaut == actif) return;
  if (enCours_) {
    tampon_[indexEnCours_].fin = t;
    enCours_ = false;
  }
  if (actif == CodeDefaut::AUCUN) return;
  const EntreeAlarme e{t, 0, actif, false, 0};
  if (tampon_.size() < capacite_) {
    tampon_.push_back(e);
    indexEnCours_ = tampon_.size() - 1;
  } else {
    tampon_[prochain_] = e;
    indexEnCours_ = prochain_;
  }
  prochain_ = (indexEnCours_ + 1) % capacite_;
  enCours_ = true;
}

void HistoriqueAlarmes::acquitter(long t) {
  if (!enCours_) return;
  tampon_[indexEnCours_].acquittee = true;
  tampon_[indexEnCours_].acquitteeLe = t;
}

std::vector<EntreeAlarme> HistoriqueAlarmes::entrees() const {
  if (tampon_.size() < capacite_) return tampon_;
  std::vector<EntreeAlarme> v;
  for (std::size_t k = 0; k < capacite_; ++k) v.push_back(tampon_[(prochain_ + k) % capacite_]);
  return v;
}

std::string HistoriqueAlarmes::versCsv() const {
  std::string c = "debut;fin;defaut;libelle;acquittee\n";
  for (const EntreeAlarme& e : entrees()) {
    const Defaut* d = catalogueDefaut(e.defaut);
    c += formaterIso8601(e.debut) + ';';
    if (e.fin != 0) c += formaterIso8601(e.fin);
    c += ';';
    c += d != nullptr ? d->codeTexte : "";
    c += ';';
    c += d != nullptr ? d->libelle : "";
    c += e.acquittee ? ";1\n" : ";0\n";
  }
  return c;
}

long lireIso8601(const std::string& s) {
  long y, mo, d, h, mi, se;
  if (s.size() < 20 || s[4] != '-' || s[7] != '-' || s[10] != 'T' || s[13] != ':' ||
      s[16] != ':' || s[19] != 'Z')
    return -1;
  if (!chiffres(s, 0, 4, y) || !chiffres(s, 5, 2, mo) || !chiffres(s, 8, 2, d) ||
      !chiffres(s, 11, 2, h) || !chiffres(s, 14, 2, mi) || !chiffres(s, 17, 2, se))
    return -1;
  if (mo < 1 || mo > 12 || d < 1 || d > 31 || h > 23 || mi > 59 || se > 59) return -1;
  return joursDepuisEpoch(y, mo, d) * JOUR_S + h * 3600 + mi * 60 + se;
}

std::vector<std::string> fichiersEntre(long debut, long fin) {
  std::vector<std::string> f;
  if (fin < debut) return f;
  const long premierJour = debut / JOUR_S;
  const long dernierJour = fin / JOUR_S;
  for (long j = premierJour; j <= dernierJour; ++j) f.push_back(nomFichierJour(j * JOUR_S));
  return f;
}

bool ligneDansIntervalle(const std::string& ligne, long debut, long fin) {
  const long t = lireIso8601(ligne.substr(0, 20));
  return t >= 0 && t >= debut && t <= fin;
}

}  // namespace ddf

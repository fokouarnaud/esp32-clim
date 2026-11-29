#include "ddf/journal/journal.h"

#include <cstdio>

namespace ddf {

namespace {

struct DateUtc {
  int annee, mois, jour, heure, minute, seconde;
};

// Algorithme « civil_from_days » (H. Hinnant), indépendant de la libc.
DateUtc decomposer(long epoch) {
  long jours = epoch / 86400L;
  long reste = epoch % 86400L;
  if (reste < 0) {
    reste += 86400L;
    --jours;
  }
  const long z = jours + 719468L;
  const long ere = (z >= 0 ? z : z - 146096L) / 146097L;
  const long doe = z - ere * 146097L;
  const long yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
  const long doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
  const long mp = (5 * doy + 2) / 153;
  const long d = doy - (153 * mp + 2) / 5 + 1;
  const long m = mp < 10 ? mp + 3 : mp - 9;
  const long y = yoe + ere * 400 + (m <= 2 ? 1 : 0);
  return DateUtc{static_cast<int>(y), static_cast<int>(m), static_cast<int>(d),
                 static_cast<int>(reste / 3600), static_cast<int>((reste % 3600) / 60),
                 static_cast<int>(reste % 60)};
}

void ajouterNombre(std::string& s, const Mesure& m, const char* format) {
  if (!m.estValide()) return;
  char tampon[24];
  std::snprintf(tampon, sizeof tampon, format, static_cast<double>(m.valeur));
  s += tampon;
}

char drapeau(Qualite q) {
  switch (q) {
    case Qualite::OK: return 'O';
    case Qualite::HORS_PLAGE: return 'H';
    default: return 'I';
  }
}

std::string sansSeparateurs(const std::string& texte) {
  std::string s = texte;
  for (char& c : s)
    if (c == ';' || c == '\n' || c == '\r') c = '_';
  return s;
}

}  // namespace

std::string formaterIso8601(long epochUtc) {
  const DateUtc d = decomposer(epochUtc);
  char tampon[24];
  std::snprintf(tampon, sizeof tampon, "%04d-%02d-%02dT%02d:%02d:%02dZ", d.annee, d.mois, d.jour,
                d.heure, d.minute, d.seconde);
  return tampon;
}

std::string nomFichierJour(long epochUtc) {
  const DateUtc d = decomposer(epochUtc);
  char tampon[24];
  std::snprintf(tampon, sizeof tampon, "/log/%04d%02d%02d.csv", d.annee, d.mois, d.jour);
  return tampon;
}

std::string enTeteCsv() {
  char version[32];
  std::snprintf(version, sizeof version, "# cf-ddf csv v%d\n", VERSION_FORMAT_CSV);
  std::string h = version;
  h += "ts_iso;mode;cmp_on";
  for (std::size_t i = 0; i < NB_VOIES; ++i) {
    h += ';';
    h += codeVoieTexte(static_cast<CodeVoie>(i));
  }
  h += ";TSAT_EV;TSAT_CD;SH;SC;APP_CD;DT_REF;defaut_actif;etiquette;qualite_flags\n";
  return h;
}

const char* modeTexte(ModeEchantillon m) {
  switch (m) {
    case ModeEchantillon::NORMAL: return "normal";
    case ModeEchantillon::DEMARRAGE: return "demarrage";
    case ModeEchantillon::DEGIVRAGE: return "degivrage";
    case ModeEchantillon::PORTE: return "porte";
    case ModeEchantillon::BYPASS: return "bypass";
    case ModeEchantillon::APPRENTISSAGE: return "apprentissage";
  }
  return "?";
}

std::string ligneCsv(const Echantillon& e, ModeEchantillon mode, bool compresseurOn,
                     const GrandeursDerivees& g, CodeDefaut defautActif,
                     const std::string& etiquette) {
  std::string l = formaterIso8601(e.ts);
  l += ';';
  l += modeTexte(mode);
  l += compresseurOn ? ";1" : ";0";
  for (std::size_t i = 0; i < NB_VOIES; ++i) {
    const CodeVoie c = static_cast<CodeVoie>(i);
    l += ';';
    const bool tor = c == CodeVoie::PORTE || c == CodeVoie::DEGIV;
    ajouterNombre(l, e.mesures[i], tor ? "%.0f" : "%.2f");
  }
  const Mesure* derivees[] = {&g.tsatEvap,    &g.tsatCond,     &g.surchauffe,
                              &g.sousRefroid, &g.approcheCond, &g.dtRefoulement};
  for (const Mesure* m : derivees) {
    l += ';';
    ajouterNombre(l, *m, "%.2f");
  }
  l += ';';
  const Defaut* d = catalogueDefaut(defautActif);
  if (d != nullptr) l += d->codeTexte;
  l += ';';
  l += sansSeparateurs(etiquette);
  l += ';';
  for (std::size_t i = 0; i < NB_VOIES; ++i) l += drapeau(e.mesures[i].qualite);
  l += '\n';
  return l;
}

bool GestionEtiquettes::classeValide(const std::string& classe) {
  if (classe == "normal" || classe == "degivrage" || classe == "maintenance") return true;
  for (int i = 1; i <= static_cast<int>(NB_DEFAUTS); ++i)
    if (classe == catalogueDefaut(static_cast<CodeDefaut>(i))->codeTexte) return true;
  return false;
}

bool GestionEtiquettes::demarrer(long t, const std::string& classe, const std::string& auteur) {
  if (ouverte_ || !classeValide(classe)) return false;
  ouverte_ = true;
  classe_ = classe;
  auteur_ = auteur;
  debut_ = t;
  fin_ = 0;
  return true;
}

bool GestionEtiquettes::terminer(long t) {
  if (!ouverte_ || t < debut_) return false;
  ouverte_ = false;
  fin_ = t;
  return true;
}

std::string GestionEtiquettes::etiquetteActive() const { return ouverte_ ? classe_ : std::string(); }

}  // namespace ddf

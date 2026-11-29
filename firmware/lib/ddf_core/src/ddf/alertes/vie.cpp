#include "ddf/alertes/vie.h"

#include <cstdio>

#include "ddf/alertes/alertes.h"

namespace ddf {

namespace {
constexpr long JOUR_S = 86400L;

std::string tronquer(std::string s) {
  if (s.size() > SMS_LONGUEUR_MAX) s.resize(SMS_LONGUEUR_MAX);
  return s;
}
}  // namespace

SuiviSysteme::SuiviSysteme(const ParametresVie& p) : p_(p), dernierJourBilan_(-1) {}

long SuiviSysteme::dureeCoupureASignaler(long maintenant, long derniereVie) const {
  if (derniereVie <= 0 || derniereVie > maintenant) return 0;
  const long duree = maintenant - derniereVie;
  return duree > p_.seuilCoupureS ? duree : 0;
}

bool SuiviSysteme::bilanDu(long maintenant) {
  if (!p_.bilanQuotidienActif) return false;
  const long local = maintenant + p_.decalageUtcS;
  const long jour = local / JOUR_S;
  const long heure = (local % JOUR_S) / 3600;
  if (jour == dernierJourBilan_ || heure < p_.heureBilanLocale) return false;
  dernierJourBilan_ = jour;
  return true;
}

std::string formaterSmsRetourSecteur(const char* installation, long dureeCoupureS) {
  char t[96];
  std::snprintf(t, sizeof t, " RETOUR SECTEUR apres coupure de %ldh%02ld. Surveiller la remontee en froid.",
                dureeCoupureS / 3600, (dureeCoupureS % 3600) / 60);
  return tronquer(std::string(installation) + t);
}

std::string formaterSmsBilan(const char* installation, const Mesure& tAmb, int nbAlarmes24h,
                             CodeDefaut defautActif) {
  char temp[16];
  if (tAmb.estValide())
    std::snprintf(temp, sizeof temp, "%.1fC", static_cast<double>(tAmb.valeur));
  else
    std::snprintf(temp, sizeof temp, "?");
  char n[48];
  std::snprintf(n, sizeof n, ". %d alarme(s) en 24h. ", nbAlarmes24h);
  const Defaut* d = catalogueDefaut(defautActif);
  const std::string etat = d != nullptr ? std::string("Defaut actif ") + d->codeTexte + " " + d->libelle
                                        : std::string("aucun defaut actif");
  return tronquer(std::string(installation) + " BILAN T=" + temp + n + etat + ".");
}

}  // namespace ddf

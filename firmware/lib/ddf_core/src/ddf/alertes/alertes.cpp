#include "ddf/alertes/alertes.h"

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstring>

namespace ddf {

namespace {

constexpr std::size_t MAX_CONTACTS = 3;

std::string tronquer(std::string s) {
  if (s.size() > SMS_LONGUEUR_MAX) s.resize(SMS_LONGUEUR_MAX);
  return s;
}

}  // namespace

std::string formaterSms(const char* installation, CodeDefaut d, const Mesure& tAmb) {
  const Defaut* def = catalogueDefaut(d);
  if (def == nullptr) return std::string();
  char temp[16];
  if (tAmb.estValide())
    std::snprintf(temp, sizeof temp, "%.1fC", static_cast<double>(tAmb.valeur));
  else
    std::snprintf(temp, sizeof temp, "?");
  std::string s = std::string(installation) + " ALERTE " + def->codeTexte + " " + def->libelle +
                  ". T=" + temp + ". " + def->actionDepannage;
  return tronquer(s);
}

std::string formaterSmsFin(const char* installation, CodeDefaut d) {
  const Defaut* def = catalogueDefaut(d);
  if (def == nullptr) return std::string();
  return tronquer(std::string(installation) + " FIN " + def->codeTexte + " " + def->libelle +
                  " : retour a la normale.");
}

bool estAcquittementSms(const char* texte) {
  if (texte == nullptr) return false;
  std::string s;
  for (const char* p = texte; *p != '\0'; ++p)
    if (!std::isspace(static_cast<unsigned char>(*p)))
      s.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(*p))));
  return s == "ok";
}

GestionNotifications::GestionNotifications(const ParametresAlertes& p)
    : p_(p), courant_(CodeDefaut::AUCUN), debut_(0), niveau_(0), acquitte_(false),
      dernierRappel_(0) {}

void GestionNotifications::definirContacts(const std::vector<Contact>& contacts) {
  contacts_.clear();
  for (const Contact& c : contacts)
    if (c.actif) contacts_.push_back(c);
  std::stable_sort(contacts_.begin(), contacts_.end(),
                   [](const Contact& a, const Contact& b) { return a.rang < b.rang; });
  if (contacts_.size() > MAX_CONTACTS) contacts_.resize(MAX_CONTACTS);
}

std::vector<ActionNotification> GestionNotifications::traiter(long t, CodeDefaut defautConfirme) {
  std::vector<ActionNotification> actions;
  if (contacts_.empty()) return actions;

  // Changement d'état : nouveau défaut ou fin de défaut (CA3).
  if (defautConfirme != courant_) {
    const CodeDefaut precedent = courant_;
    courant_ = defautConfirme;
    if (defautConfirme == CodeDefaut::AUCUN) {
      actions.push_back({Canal::SMS, 0, TypeMessage::FIN, precedent});
      return actions;
    }
    debut_ = t;
    dernierRappel_ = t;
    niveau_ = 0;
    acquitte_ = false;
    actions.push_back({Canal::SMS, 0, TypeMessage::DEFAUT, defautConfirme});
    return actions;
  }
  if (courant_ == CodeDefaut::AUCUN || acquitte_) return actions;

  // Escalade (CA2) : appel du contact courant, SMS au suivant.
  const std::size_t n = contacts_.size();
  if (niveau_ < n && t - debut_ >= p_.delaiAppelS * static_cast<long>(niveau_ + 1)) {
    actions.push_back({Canal::APPEL, niveau_, TypeMessage::DEFAUT, courant_});
    if (niveau_ + 1 < n) actions.push_back({Canal::SMS, niveau_ + 1, TypeMessage::DEFAUT, courant_});
    ++niveau_;
    return actions;
  }

  // Rappel (CA3) au plus toutes les 60 min, une fois l'escalade épuisée.
  if (niveau_ >= n && t - dernierRappel_ >= p_.intervalleRappelS) {
    actions.push_back({Canal::SMS, 0, TypeMessage::RAPPEL, courant_});
    dernierRappel_ = t;
  }
  return actions;
}

void GestionNotifications::acquitter() { acquitte_ = true; }

std::vector<EnvoiGsm> preparerEnvois(const std::vector<ActionNotification>& actions,
                                     const std::vector<Contact>& contacts, const char* installation,
                                     const Mesure& tAmb) {
  std::vector<EnvoiGsm> envois;
  for (const ActionNotification& a : actions) {
    if (a.contact >= contacts.size()) continue;
    EnvoiGsm e{contacts[a.contact].numero, a.canal == Canal::APPEL, std::string()};
    if (!e.appel)
      e.texte = a.type == TypeMessage::FIN ? formaterSmsFin(installation, a.defaut)
                                           : formaterSms(installation, a.defaut, tAmb);
    envois.push_back(e);
  }
  return envois;
}

}  // namespace ddf

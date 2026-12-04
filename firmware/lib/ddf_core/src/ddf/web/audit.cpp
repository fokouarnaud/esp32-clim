#include "ddf/web/audit.h"

#include <cstdio>

#include "ddf/journal/journal.h"

namespace ddf {

namespace {

const char* texteAction(ActionWeb a) {
  switch (a) {
    case ActionWeb::LIRE: return "LIRE";
    case ActionWeb::MODIFIER_PARAMETRE: return "MODIFIER_PARAMETRE";
    case ActionWeb::ETIQUETER: return "ETIQUETER";
    case ActionWeb::BYPASS: return "BYPASS";
    case ActionWeb::APPRENTISSAGE: return "APPRENTISSAGE";
    case ActionWeb::ETALONNER: return "ETALONNER";
    case ActionWeb::ACQUITTER: return "ACQUITTER";
    case ActionWeb::GERER_CONTACTS: return "GERER_CONTACTS";
    case ActionWeb::REARMER: return "REARMER";
  }
  return "?";
}

std::string nombre(float v) {
  char t[24];
  std::snprintf(t, sizeof t, "%g", static_cast<double>(v));
  return t;
}

}  // namespace

JournalAudit::JournalAudit(std::size_t capacite) : capacite_(capacite == 0 ? 1 : capacite) {}

void JournalAudit::enregistrer(const EntreeAudit& e) {
  if (e_.size() >= capacite_) e_.erase(e_.begin());
  e_.push_back(e);
}

std::vector<EntreeAudit> JournalAudit::entrees() const { return e_; }

std::string JournalAudit::ligneCsv(const EntreeAudit& e) {
  return formaterIso8601(e.ts) + ';' + e.login + ';' + texteAction(e.action) + ';' + e.cible + ';' +
         nombre(e.ancienne) + ';' + nombre(e.nouvelle) + ';' + std::to_string(e.resultat) + '\n';
}

int modifierParametreAudite(TableParametres& t, JournalAudit& j, long ts, const Utilisateur* u,
                            bool sessionValide, const char* cle, float valeur) {
  const Role role = u != nullptr ? u->role : Role::LECTEUR;
  int code = codeHttp(sessionValide && u != nullptr, role, ActionWeb::MODIFIER_PARAMETRE);
  const Parametre* p = t.trouver(cle);
  const float ancienne = p != nullptr ? p->valeur : 0.0f;
  if (code == 200 && !t.modifier(cle, valeur)) code = 400;
  j.enregistrer({ts, u != nullptr && sessionValide ? u->login : std::string("-"),
                 ActionWeb::MODIFIER_PARAMETRE, cle != nullptr ? cle : "", ancienne, valeur, code});
  return code;
}

}  // namespace ddf

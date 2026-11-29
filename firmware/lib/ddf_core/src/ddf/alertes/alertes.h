// Alertes sans internet (SIM800L) — US-D1 (AGENTS.md, PRD-3).
// Ce module décide QUOI envoyer et À QUI ; le pilote GSM l'exécute.
#pragma once

#include <string>
#include <vector>

#include "ddf/modele/modele.h"

namespace ddf {

constexpr std::size_t SMS_LONGUEUR_MAX = 160;  // un SMS GSM 7 bits

// Message court ASCII : installation, code et libellé du défaut, T enceinte, action.
std::string formaterSms(const char* installation, CodeDefaut d, const Mesure& tAmb);
std::string formaterSmsFin(const char* installation, CodeDefaut d);

// CA4 : réponse « OK » (casse et espaces ignorés).
bool estAcquittementSms(const char* texte);

// Entité Contact (PRD-4). Les numéros vivent en NVS, jamais dans le dépôt.
struct Contact {
  std::string nom;
  std::string numero;
  int rang;  // 1 = premier appelé
  bool actif;
};

enum class Canal : unsigned char { SMS, APPEL };
enum class TypeMessage : unsigned char { DEFAUT, RAPPEL, FIN };

// Entité Notification (PRD-4), côté décision.
struct ActionNotification {
  Canal canal;
  std::size_t contact;  // index dans contacts() (triés par rang)
  TypeMessage type;
  CodeDefaut defaut;
};

// Envoi concret à confier au modem : numéro, appel ou SMS, texte du SMS.
struct EnvoiGsm {
  std::string numero;
  bool appel;
  std::string texte;  // vide pour un appel
};

// Traduit les décisions en envois ; un index de contact invalide est ignoré.
std::vector<EnvoiGsm> preparerEnvois(const std::vector<ActionNotification>& actions,
                                     const std::vector<Contact>& contacts, const char* installation,
                                     const Mesure& tAmb);

struct ParametresAlertes {
  long delaiAppelS = 600;    // CA2 : appel si non acquitté après ce délai
  long intervalleRappelS = 3600;  // CA3 : rappel au plus toutes les 60 min
};

class GestionNotifications {
 public:
  explicit GestionNotifications(const ParametresAlertes& p = ParametresAlertes());

  // Garde au plus 3 contacts actifs, triés par rang (CA2).
  void definirContacts(const std::vector<Contact>& contacts);
  const std::vector<Contact>& contacts() const { return contacts_; }

  // Un appel par cycle avec le défaut CONFIRMÉ courant (AUCUN sinon).
  std::vector<ActionNotification> traiter(long t, CodeDefaut defautConfirme);

  void acquitter();  // depuis la page web ou un SMS « OK »

 private:
  ParametresAlertes p_;
  std::vector<Contact> contacts_;
  CodeDefaut courant_;
  long debut_;
  std::size_t niveau_;     // nombre d'appels d'escalade déjà émis
  bool acquitte_;
  long dernierRappel_;
};

}  // namespace ddf

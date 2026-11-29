// Pilote SIM800L non bloquant — US-D1 (transport SMS / appel, acquittement par SMS), NF4.
// File de tâches ; chaque tâche = suite d'étapes « envoyer, attendre un motif, délai max ».
#pragma once

#include <deque>
#include <string>
#include <vector>

#include "ddf/hal/bus.h"
#include "ddf/alertes/gsm.h"

namespace ddf {

struct EtapeModem {
  std::string envoi;
  std::string attente;   // motif attendu dans la réponse ("OK", ">", "+CMGS"…)
  long delaiMaxMs;
  long pauseAvantMs;     // attente avant l'envoi (ex. durée de sonnerie avant ATH)
};

enum class TypeTache : unsigned char { INITIALISATION, SMS, APPEL };

struct ResultatTache {
  int id;
  TypeTache type;
  bool succes;
};

class ModemGsm {
 public:
  explicit ModemGsm(LiaisonSerie& uart);

  int initialiser();                                           // retourne l'id de tâche
  int envoyerSms(const std::string& numero, const std::string& texte);  // -1 si numéro invalide
  int appeler(const std::string& numero, long dureeSonnerieMs = 25000);

  void traiter(long tMs);  // à appeler à chaque tour de boucle, ne bloque jamais

  std::vector<ResultatTache> resultats();  // vide la liste des tâches terminées
  std::vector<SmsRecu> smsRecus();         // vide la liste des SMS reçus
  bool occupe() const { return !taches_.empty(); }

 private:
  struct Tache {
    int id;
    TypeTache type;
    std::vector<EtapeModem> etapes;
  };
  int ajouter(TypeTache type, std::vector<EtapeModem> etapes);
  void lireUart();
  void terminer(bool succes);

  LiaisonSerie& uart_;
  std::deque<Tache> taches_;
  std::size_t etape_;
  bool envoye_;
  long debutEtapeMs_;
  long finPauseMs_;
  bool pauseArmee_;
  int prochainId_;
  std::string tampon_;
  std::string ligne_;
  std::string enteteCmt_;
  std::vector<ResultatTache> resultats_;
  std::vector<SmsRecu> sms_;
};

}  // namespace ddf

// Protocole AT du SIM800L (partie logique du pilote GSM) — US-D1 transport et CA4.
// Le pilote `real` écrit ces chaînes sur l'UART2 et transmet les trames reçues.
#pragma once

#include <string>
#include <vector>

#include "ddf/alertes/alertes.h"

namespace ddf {

// Numéro E.164 : '+' suivi de 8 à 15 chiffres. Refuse tout autre caractère (anti-injection AT).
bool numeroValide(const std::string& numero);

std::vector<std::string> atInitialisation();  // mode texte + SMS reçus poussés sur l'UART

// Envoi SMS en deux temps : commande, puis (après l'invite '>') corps terminé par Ctrl-Z.
std::string atEnvoiSms(const std::string& numero);  // "" si numéro invalide
std::string corpsSms(const std::string& texte);     // caractères de contrôle retirés + "\x1A"

std::string atAppel(const std::string& numero);  // "" si numéro invalide
std::string atRaccrocher();

struct SmsRecu {
  std::string numero;
  std::string texte;
};

// Trame "+CMT: \"<numero>\",\"\",\"<date>\"\r\n<texte>\r\n". false si autre trame.
bool analyserCmt(const std::string& trame, SmsRecu& sms);

// CA4 : « OK » accepté seulement s'il vient d'un contact actif (pas de n'importe quel numéro).
bool acquittementValide(const SmsRecu& sms, const std::vector<Contact>& contacts);

}  // namespace ddf

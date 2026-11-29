#include "ddf/alertes/gsm.h"

#include <cctype>

namespace ddf {

namespace {
constexpr std::size_t CHIFFRES_MIN = 8;
constexpr std::size_t CHIFFRES_MAX = 15;
const char CTRL_Z = '\x1A';
const std::string ENTETE_CMT = "+CMT: \"";
}  // namespace

bool numeroValide(const std::string& numero) {
  if (numero.size() < 1 + CHIFFRES_MIN || numero.size() > 1 + CHIFFRES_MAX || numero[0] != '+')
    return false;
  for (std::size_t i = 1; i < numero.size(); ++i)
    if (!std::isdigit(static_cast<unsigned char>(numero[i]))) return false;
  return true;
}

std::vector<std::string> atInitialisation() {
  return {"AT\r", "ATE0\r", "AT+CMGF=1\r", "AT+CNMI=2,2,0,0,0\r"};
}

std::string atEnvoiSms(const std::string& numero) {
  return numeroValide(numero) ? "AT+CMGS=\"" + numero + "\"\r" : std::string();
}

std::string corpsSms(const std::string& texte) {
  std::string s;
  for (char c : texte)
    if (static_cast<unsigned char>(c) >= 0x20) s.push_back(c);
  s.push_back(CTRL_Z);
  return s;
}

std::string atAppel(const std::string& numero) {
  return numeroValide(numero) ? "ATD" + numero + ";\r" : std::string();
}

std::string atRaccrocher() { return "ATH\r"; }

bool analyserCmt(const std::string& trame, SmsRecu& sms) {
  if (trame.compare(0, ENTETE_CMT.size(), ENTETE_CMT) != 0) return false;
  const std::size_t finNumero = trame.find('"', ENTETE_CMT.size());
  const std::size_t debutTexte = trame.find("\r\n");
  if (finNumero == std::string::npos || debutTexte == std::string::npos) return false;
  std::size_t finTexte = trame.find("\r\n", debutTexte + 2);
  if (finTexte == std::string::npos) finTexte = trame.size();
  sms.numero = trame.substr(ENTETE_CMT.size(), finNumero - ENTETE_CMT.size());
  sms.texte = trame.substr(debutTexte + 2, finTexte - debutTexte - 2);
  return true;
}

bool acquittementValide(const SmsRecu& sms, const std::vector<Contact>& contacts) {
  if (!estAcquittementSms(sms.texte.c_str())) return false;
  for (const Contact& c : contacts)
    if (c.actif && c.numero == sms.numero) return true;
  return false;
}

}  // namespace ddf

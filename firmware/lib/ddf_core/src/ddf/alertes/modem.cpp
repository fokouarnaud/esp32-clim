#include "ddf/alertes/modem.h"

namespace ddf {

namespace {
constexpr long DELAI_OK_MS = 2000;
constexpr long DELAI_INVITE_MS = 3000;
constexpr long DELAI_ENVOI_SMS_MS = 60000;
constexpr long DELAI_APPEL_MS = 5000;
constexpr std::size_t TAMPON_MAX = 512;
}  // namespace

ModemGsm::ModemGsm(LiaisonSerie& uart)
    : uart_(uart), etape_(0), envoye_(false), debutEtapeMs_(0), finPauseMs_(0), pauseArmee_(false),
      prochainId_(1) {}

int ModemGsm::ajouter(TypeTache type, std::vector<EtapeModem> etapes) {
  const int id = prochainId_++;
  taches_.push_back(Tache{id, type, std::move(etapes)});
  return id;
}

int ModemGsm::initialiser() {
  std::vector<EtapeModem> e;
  for (const std::string& c : atInitialisation()) e.push_back({c, "OK", DELAI_OK_MS, 0});
  return ajouter(TypeTache::INITIALISATION, e);
}

int ModemGsm::envoyerSms(const std::string& numero, const std::string& texte) {
  if (!numeroValide(numero)) return -1;
  return ajouter(TypeTache::SMS, {{atEnvoiSms(numero), ">", DELAI_INVITE_MS, 0},
                                  {corpsSms(texte), "+CMGS", DELAI_ENVOI_SMS_MS, 0}});
}

int ModemGsm::appeler(const std::string& numero, long dureeSonnerieMs) {
  if (!numeroValide(numero)) return -1;
  return ajouter(TypeTache::APPEL, {{atAppel(numero), "OK", DELAI_APPEL_MS, 0},
                                    {atRaccrocher(), "OK", DELAI_OK_MS, dureeSonnerieMs}});
}

void ModemGsm::lireUart() {
  for (int c = uart_.lireOctet(); c >= 0; c = uart_.lireOctet()) {
    const char ch = static_cast<char>(c);
    tampon_.push_back(ch);
    if (tampon_.size() > TAMPON_MAX) tampon_.erase(0, tampon_.size() - TAMPON_MAX);
    if (ch == '\r') continue;
    if (ch != '\n') {
      ligne_.push_back(ch);
      continue;
    }
    if (!enteteCmt_.empty()) {
      SmsRecu s;
      if (analyserCmt(enteteCmt_ + "\r\n" + ligne_ + "\r\n", s)) sms_.push_back(s);
      enteteCmt_.clear();
    } else if (ligne_.rfind("+CMT:", 0) == 0) {
      enteteCmt_ = ligne_;
    }
    ligne_.clear();
  }
}

void ModemGsm::terminer(bool succes) {
  resultats_.push_back({taches_.front().id, taches_.front().type, succes});
  taches_.pop_front();
  etape_ = 0;
  envoye_ = false;
  pauseArmee_ = false;
}

void ModemGsm::traiter(long tMs) {
  lireUart();
  if (taches_.empty()) return;
  const EtapeModem& e = taches_.front().etapes[etape_];
  if (!envoye_) {
    if (e.pauseAvantMs > 0) {
      if (!pauseArmee_) {
        finPauseMs_ = tMs + e.pauseAvantMs;
        pauseArmee_ = true;
      }
      if (tMs < finPauseMs_) return;
    }
    tampon_.clear();
    uart_.ecrire(e.envoi);
    envoye_ = true;
    debutEtapeMs_ = tMs;
    return;
  }
  if (tampon_.find(e.attente) != std::string::npos) {
    ++etape_;
    envoye_ = false;
    pauseArmee_ = false;
    if (etape_ >= taches_.front().etapes.size()) terminer(true);
  } else if (tMs - debutEtapeMs_ >= e.delaiMaxMs) {
    terminer(false);
  }
}

std::vector<ResultatTache> ModemGsm::resultats() {
  std::vector<ResultatTache> r;
  r.swap(resultats_);
  return r;
}

std::vector<SmsRecu> ModemGsm::smsRecus() {
  std::vector<SmsRecu> s;
  s.swap(sms_);
  return s;
}

}  // namespace ddf

// Banc des alertes sans internet (US-D1, US-D3) : simule la chaîne complète sur PC.
//   armoire (scénario rejoué) -> ControleurDdf -> GestionNotifications -> preparerEnvois
//   -> ModemGsm (vrai pilote AT) -> SIM800L simulé -> téléphones des contacts (affichés)
// et, dans l'autre sens, des SMS reçus (« ETAT », « OK ») injectés à des instants donnés.
// C'est le même code que main_real.cpp ; seule la liaison série vers le SIM800L est simulée.
//
// Usage : banc_alertes <scenario 0..10> [delai_appel_s]   (0 = NORMAL, n = Fn ; défaut 3 et 600)
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <string>
#include <vector>

#include "ddf/alertes/modem.h"
#include "ddf/alertes/sms_etat.h"
#include "ddf/controleur.h"

using namespace ddf;

namespace {

const char* const INSTALLATION = "CF-01";
long tCourantMs = 0;

std::string heure(long ms) {
  char t[32];
  const long s = ms / 1000;
  std::snprintf(t, sizeof t, "t=%5lds (%02ld:%02ld)", s, s / 60, s % 60);
  return t;
}

std::string lisible(const std::string& at) {
  std::string r;
  for (char c : at) {
    if (c == '\r') continue;
    if (c == '\x1A') r += "<Ctrl-Z>";
    else r.push_back(c);
  }
  return r;
}

// Numéros factices (jamais de vrais numéros dans le dépôt).
const std::vector<Contact> kContacts = {{"Technicien", "+237600000001", 1, true},
                                        {"Exploitant", "+237600000002", 2, true},
                                        {"Encadreur", "+237600000003", 3, true}};

const char* nomContact(const std::string& numero) {
  for (const Contact& c : kContacts)
    if (c.numero == numero) return c.nom.c_str();
  return "numero inconnu";
}

// SIM800L simulé : répond comme le module et affiche ce qui arrive sur les téléphones.
class Sim800lSimule : public LiaisonSerie {
 public:
  void ecrire(const std::string& t) override {
    std::printf("  %s  ESP32 -> SIM800L : %s\n", heure(tCourantMs).c_str(), lisible(t).c_str());
    if (t.rfind("AT+CMGS=\"", 0) == 0) {
      destinataire_ = t.substr(9, t.find('"', 9) - 9);
      repondre("\r\n> ");
    } else if (!t.empty() && t.back() == '\x1A') {
      std::printf("  %s  >>> SMS recu par %s (%s) : \"%s\"\n", heure(tCourantMs).c_str(),
                  nomContact(destinataire_), destinataire_.c_str(),
                  t.substr(0, t.size() - 1).c_str());
      repondre("\r\n+CMGS: 1\r\n\r\nOK\r\n");
    } else if (t.rfind("ATD", 0) == 0) {
      const std::string n = t.substr(3, t.find(';') - 3);
      std::printf("  %s  >>> Le telephone de %s (%s) SONNE\n", heure(tCourantMs).c_str(), nomContact(n), n.c_str());
      repondre("\r\nOK\r\n");
    } else {
      repondre("\r\nOK\r\n");
    }
  }
  int lireOctet() override {
    if (aLire_.empty()) return -1;
    const char c = aLire_.front();
    aLire_.pop_front();
    return static_cast<unsigned char>(c);
  }
  // Un contact envoie un SMS à la SIM de l'armoire : le module le pousse sur l'UART (+CMT).
  void smsEntrant(const std::string& numero, const std::string& texte) {
    std::printf("  %s  <<< %s (%s) envoie \"%s\" a l'armoire\n", heure(tCourantMs).c_str(),
                nomContact(numero), numero.c_str(), texte.c_str());
    repondre("+CMT: \"" + numero + "\",\"\",\"26/12/02,03:12:00+04\"\r\n" + texte + "\r\n");
  }

 private:
  void repondre(const std::string& s) {
    for (char c : s) aLire_.push_back(c);
  }
  std::deque<char> aLire_;
  std::string destinataire_;
};

struct SmsProgramme {
  long t;
  std::string numero;
  std::string texte;
};

}  // namespace

int main(int argc, char** argv) {
  const int scenario = argc > 1 ? std::atoi(argv[1]) : 3;
  const long delaiAppel = argc > 2 ? std::atol(argv[2]) : 600;

  const ParametresScenario ps;
  SourceScenario source(GenerateurScenario(static_cast<CodeDefaut>(scenario), 2024, ps));
  TableParametres parametres;
  parametres.modifier("delai_appel_s", static_cast<float>(delaiAppel));
  ControleurDdf c(source, parametres, ps.courantNominalA);
  const GenerateurScenario sain(CodeDefaut::AUCUN, 7, ps);
  ApprentissageReference apprentissage;
  for (long t = 0; t <= 24L * 3600L; t += 10) {
    const Echantillon e = sain.echantillon(t);
    apprentissage.ajouter(t, extraireGrandeurs(e, calculerGrandeurs(e, sain.courantNominal())), t >= 300, false);
  }
  ReferenceSaine ref = referenceParDefaut();
  if (apprentissage.terminer(ref) == ResultatApprentissage::ACCEPTE) c.definirReference(ref);
  c.definirContacts(kContacts);

  Sim800lSimule sim;
  ModemGsm modem(sim);
  modem.initialiser();

  // Scénario de démonstration : interrogation avant et pendant le défaut, numéro inconnu ignoré,
  // pas de réponse (escalade par appels), puis acquittement « OK » par l'exploitant.
  const long tConf = 3600 + 340;  // ordre de grandeur de la confirmation (affiché par le banc)
  std::vector<SmsProgramme> programme = {
      {3300, "+237600000001", "ETAT"},
      {3300 + 60, "+237699999999", "ETAT"},
      {tConf + 120, "+237600000002", "Etat"},
      {tConf + 2 * delaiAppel + 120, "+237600000002", "OK"},
  };

  std::printf("Banc des alertes CF-DDF : scenario %s, defaut introduit a t=3600 s, appel si non acquitte "
              "apres %ld s\nContacts (factices) : Technicien, Exploitant, Encadreur\n\n",
              scenario == 0 ? "NORMAL" : ("F" + std::to_string(scenario)).c_str(), delaiAppel);

  EtatDiagnostic etatPrec = EtatDiagnostic::AUCUN;
  ResultatCycle dernier{};
  const long fin = tConf + 2 * delaiAppel + 400;
  for (long u = 0; u < 3000; u += 10) c.cycle(u);  // armoire saine depuis t = 0, rien à afficher
  for (long t = 3000; t <= fin; t += 10) {
    dernier = c.cycle(t);
    if (dernier.diagnostic.etat != etatPrec) {
      const Defaut* d = catalogueDefaut(dernier.diagnostic.defaut);
      std::printf("%s  DIAGNOSTIC : %s %s\n", heure(t * 1000).c_str(), texteEtatDiagnostic(dernier.diagnostic.etat),
                  d != nullptr ? d->codeTexte : "");
      etatPrec = dernier.diagnostic.etat;
    }
    for (const EnvoiGsm& e : preparerEnvois(dernier.notifications, kContacts, INSTALLATION,
                                            dernier.echantillon.m(CodeVoie::T_AMB))) {
      if (e.appel) modem.appeler(e.numero);
      else modem.envoyerSms(e.numero, e.texte);
    }
    tCourantMs = t * 1000;
    for (const SmsProgramme& p : programme)
      if (p.t == t) sim.smsEntrant(p.numero, p.texte);
    // 10 s de boucle principale, par pas de 100 ms (le pilote ne bloque jamais).
    for (long ms = 0; ms < 10000; ms += 100) {
      tCourantMs = t * 1000 + ms;
      modem.traiter(tCourantMs);
      for (const SmsRecu& s : modem.smsRecus()) {  // même traitement que main_real.cpp
        if (acquittementValide(s, kContacts)) {
          c.acquitter();
          std::printf("  %s  ACQUITTE par %s : fin des appels et rappels\n", heure(tCourantMs).c_str(),
                      nomContact(s.numero));
        } else if (demandeEtatValide(s, kContacts)) {
          modem.envoyerSms(s.numero, formaterSmsEtat(INSTALLATION, dernier.echantillon, dernier.derivees,
                                                     dernier.diagnostic, dernier.surete));
        } else {
          std::printf("  %s  SMS ignore (numero hors liste ou texte inconnu)\n", heure(tCourantMs).c_str());
        }
      }
    }
  }
  std::printf("\nFin du banc.\n");
  return 0;
}

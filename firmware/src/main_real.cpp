// Point d'entrée de l'env `real` — ESP32-DevKitC V4 (clone 38 broches, WROOM-32).
// Assemblage uniquement : toute la logique (diagnostic, sûreté, alertes, journal, routes,
// pilotes DS18B20 / E-S tout-ou-rien / SIM800L) vit dans ddf_core et est testée sur PC.
//
// Brochage (AGENTS.md) : relais de coupure GPIO2 (NPN, actif haut), SPI 18/19/23,
// bus 1-Wire DS18B20 GPIO13, CS SD 27, I2C 21/22
// (DS3231 0x68, SSD1306 0x3C), UART2 16/17 (SIM800L), DHT11 GPIO4,
// ADC1 : HP 32, BP 33, I compresseur 34, I ventilateur 35, U secteur 36,
// buzzer GPIO25, voyant GPIO26, ILS de porte GPIO39 (VN), opto dégivrage GPIO14.
#include <Adafruit_SSD1306.h>
#include <Arduino.h>
#include <AsyncTCP.h>
#include <DNSServer.h>
#include <ESPAsyncWebServer.h>
#include <ESPmDNS.h>
#include <RTClib.h>
#include <SD.h>
#include <WiFi.h>
#include <esp_task_wdt.h>

#if __has_include("sondes.h")
#include "sondes.h"  // CF_SONDES : 5 adresses ROM relevées à l'installation
#endif

#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#endif

#include "ddf/web/audit.h"
#include "ddf/controleur.h"
#include "ddf/diagnostic/depannage.h"
#include "ddf/journal/historique.h"
#include "ddf/journal/journal.h"
#include "ddf/surete/journal_surete.h"
#include "ddf/alertes/modem.h"
#include "ddf/alertes/sms_etat.h"
#include "ddf/acquisition/tor.h"
#include "ddf/modele/persistance.h"
#include "ddf/web/reseau.h"
#include "ddf/web/page_tableau.h"
#include "ddf/web/portail.h"
#include "ddf/web/routes.h"
#include "ddf/alertes/signalisation.h"
#include "ddf/acquisition/source_capteurs.h"
#include "ddf/surete/supervision.h"
#include "ddf/journal/surveillance_sd.h"
#include "ddf/journal/tampon_sd.h"
#include "hal_real/adaptateurs.h"

using namespace ddf;

namespace {

constexpr int BROCHE_RELAIS = 2;  // NPN (base 470 ohm) + 10 kohm base-masse + diode : repos au reset
constexpr int CS_SD = 27;
constexpr int BROCHE_DHT = 4;
constexpr long CYCLE_DDF_MS = 10000;
constexpr float COURANT_NOMINAL_A = 3.0f;  // MR22T, à confirmer à la pince
// Fluide réellement chargé (plaque de l'armoire / étiquette de recharge) : R404A, R507A, R22,
// R134a, R290 ou R407C. Le seuil hp_max_bar en découle (saturation à 57 °C) ; vérifier qu il reste
// sous le réglage du pressostat HP de l installation.
constexpr const char* FLUIDE = "R404A";
const char* const INSTALLATION = "CF-01";

hal::SpiArduino spi;
hal::OneWireArduino oneWire(BrochageReel().brocheOneWire);
hal::I2cArduino i2c;
hal::SerieArduino uartGsm(Serial2);
hal::AdcArduino adc;
hal::DhtArduino dht(BROCHE_DHT);
hal::StockageNvs nvs;
hal::BrochesArduino gpio;
EsTor tor(gpio);  // buzzer GPIO25, voyant GPIO26, ILS GPIO39, opto GPIO14
AffectationSondes affectation{};
SourceCapteurs* capteurs = nullptr;
TableParametres parametres;
ControleurDdf* controleur = nullptr;
ModemGsm modem(uartGsm);
SignalisationLocale signalisation;
HistoriqueAlarmes historique;
JournalSurete journalSurete;
JournalAudit audit;
SurveillanceSd surveillanceSd;
TamponLignes tampon;
SuperviseurTaches superviseur;
int tacheBoucle = -1;
RTC_DS3231 rtc;
Adafruit_SSD1306 ecran(128, 64, &Wire, -1);
AsyncWebServer serveur(80);
AsyncWebSocket ws("/ws");
DNSServer dns;  // portail captif : tous les noms -> 192.168.4.1 (US-E1)
DiffuseurWebSocket diffuseur;
std::vector<Contact> contacts;
Utilisateur admin{"admin", Role::ADMIN, CF_SEL_ADMIN, ""};
String jeton;  // session admin unique
String dernierJson = "{}";
ResultatCycle dernier;
long prochainCycleMs = 0;
bool sdPresente = false;

long maintenantUtc() { return static_cast<long>(rtc.now().unixtime()); }

bool sessionValide(AsyncWebServerRequest* r) {
  if (!r->hasHeader("Cookie")) return false;
  return cookieSessionValide(r->header("Cookie").c_str(), "cfddf", jeton.c_str());
}

int acces(AsyncWebServerRequest* r, Methode m) {
  const bool s = sessionValide(r);
  return controlerAcces(m, r->url().c_str(), s, s ? Role::ADMIN : Role::LECTEUR);
}

void ecrireJournal(const std::string& ligne) {
  tampon.ajouter(ligne);
  const long t = maintenantUtc();
  const std::string chemin = nomFichierJour(t);
  const bool existe = sdPresente && SD.exists(chemin.c_str());
  bool ok = false;
  if (sdPresente) {
    File f = SD.open(chemin.c_str(), FILE_APPEND);
    if (f) {
      if (besoinEnTete(existe, f.size())) f.print(enTeteCsv().c_str());
      tampon.vider([&](const std::string& l) { return f.print(l.c_str()) == l.size(); });
      ok = tampon.enAttente() == 0;
      f.close();  // fermeture à chaque écriture : rien à perdre sur coupure (US-F1 CA2)
    }
  }
  const uint64_t libre = sdPresente ? SD.totalBytes() - SD.usedBytes() : 0;
  surveillanceSd.evaluer(sdPresente, libre, ok);
}

void configurerWeb() {
  // US-E2 : tableau de bord du smartphone (AP « CF-DDF », http://cf-ddf.local ou 192.168.4.1).
  serveur.on("/", HTTP_GET, [](AsyncWebServerRequest* r) {
    r->send(acces(r, Methode::GET), "text/html; charset=utf-8", pageTableauDeBord());
  });
  serveur.on("/api/etat", HTTP_GET, [](AsyncWebServerRequest* r) {
    r->send(acces(r, Methode::GET), "application/json", dernierJson);
  });
  serveur.on("/api/alarmes", HTTP_GET, [](AsyncWebServerRequest* r) {
    r->send(acces(r, Methode::GET), "text/csv", historique.versCsv().c_str());
  });
  serveur.on("/api/depannage", HTTP_GET, [](AsyncWebServerRequest* r) {
    const FicheDepannage f = ficheDepannage(dernier.diagnostic.defaut);
    String t = String(f.titre.c_str()) + "\n";
    for (const std::string& e : f.etapes) t += String("- ") + e.c_str() + "\n";
    r->send(acces(r, Methode::GET), "text/plain; charset=utf-8", t);
  });
  serveur.on("/api/login", HTTP_POST, [](AsyncWebServerRequest* r) {
    if (!r->hasParam("mdp", true) || !verifierMotDePasse(admin, r->getParam("mdp", true)->value().c_str())) {
      r->send(401);
      return;
    }
    jeton = String(esp_random(), HEX) + String(esp_random(), HEX);
    AsyncWebServerResponse* rep = r->beginResponse(200, "text/plain", "ok");
    rep->addHeader("Set-Cookie", "cfddf=" + jeton + "; HttpOnly; SameSite=Strict");
    r->send(rep);
  });
  serveur.on("/api/acquitter", HTTP_POST, [](AsyncWebServerRequest* r) {
    const int code = acces(r, Methode::POST);
    if (code == 200) {
      controleur->acquitter();
      historique.acquitter(maintenantUtc());
    }
    r->send(code);
  });
  serveur.on("/api/parametres", HTTP_POST, [](AsyncWebServerRequest* r) {
    if (!r->hasParam("cle", true) || !r->hasParam("valeur", true)) {
      r->send(400);
      return;
    }
    const int code = modifierParametreAudite(parametres, audit, maintenantUtc(), &admin, sessionValide(r),
                                             r->getParam("cle", true)->value().c_str(),
                                             r->getParam("valeur", true)->value().toFloat());
    if (code == 200) sauvegarderParametres(nvs, parametres);  // appliqué au prochain démarrage
    r->send(code);
  });
  serveur.onNotFound([](AsyncWebServerRequest* r) {
    // Portail captif : les tests de connexion du téléphone ouvrent le tableau de bord.
    const std::string vers = redirectionPortail(r->host().c_str(), r->url().c_str());
    if (!vers.empty()) {
      r->redirect(vers.c_str());
      return;
    }
    r->send(acces(r, r->method() == HTTP_POST ? Methode::POST : Methode::GET));
  });
  serveur.addHandler(&ws);
  serveur.begin();
}

void configurerReseau() {
  const ConfigReseau c{CF_MDP_AP, CF_SSID_SITE, CF_MDP_SITE};
  if (validerConfigReseau(c) != ErreurReseau::AUCUNE) Serial.println("Config reseau invalide (secrets.h)");
  WiFi.mode(staActive(c) ? WIFI_AP_STA : WIFI_AP);
  WiFi.softAP(SSID_AP, c.motDePasseAp.c_str());
  if (staActive(c)) WiFi.begin(c.ssidSite.c_str(), c.motDePasseSite.c_str());
  MDNS.begin(NOM_MDNS);
  dns.setErrorReplyCode(DNSReplyCode::NoError);
  dns.start(53, "*", WiFi.softAPIP());
}

void traiterNotifications(const std::vector<ActionNotification>& actions, const ResultatCycle& r) {
  for (const EnvoiGsm& e : preparerEnvois(actions, contacts, INSTALLATION, r.echantillon.m(CodeVoie::T_AMB))) {
    if (e.appel) modem.appeler(e.numero);
    else modem.envoyerSms(e.numero, e.texte);
  }
}

}  // namespace

void setup() {
  // 1. Fail-safe : relais au repos avant toute autre chose (la résistance base-masse le garantit
  //    déjà pendant le reset ; on fixe ensuite le niveau explicitement).
  digitalWrite(BROCHE_RELAIS, niveauBrocheAuDemarrage(LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
  pinMode(BROCHE_RELAIS, OUTPUT);
  Wire.begin(21, 22);
  gpio.configurer(tor.brochage());  // buzzer et voyant éteints, entrées ILS / opto

  Serial.begin(115200);
  esp_task_wdt_config_t wdt{static_cast<uint32_t>(DELAI_WATCHDOG_MS), 0, true};
  esp_task_wdt_reconfigure(&wdt);
  esp_task_wdt_add(nullptr);
  tacheBoucle = superviseur.enregistrer("boucle");

  pinMode(CS_SD, OUTPUT);
  digitalWrite(CS_SD, HIGH);
  SPI.begin(18, 19, 23);
  analogSetAttenuation(ADC_11db);
  dht.begin();
#ifdef CF_SONDES
  const uint8_t adresses[5][8] = CF_SONDES;
  for (int i = 0; i < 5; ++i)
    for (int k = 0; k < 8; ++k) affectation.sondes[i].o[k] = adresses[i][k];
#else
  // Pas d'affectation : ordre de découverte. Relever les adresses et créer include/sondes.h.
  const int n = oneWire.chercher(affectation);
  Serial.printf("DS18B20 trouvees : %d (attendu 5)\n", n);
  for (int i = 0; i < n; ++i) {
    Serial.printf("  sonde %d : {", i);
    for (int k = 0; k < 8; ++k) Serial.printf("0x%02X%s", affectation.sondes[i].o[k], k < 7 ? "," : "}\n");
  }
#endif
  static SourceCapteurs source(oneWire, dht, adc, tor, affectation);
  capteurs = &source;
  if (!capteurs->initialiser()) Serial.println("Sondes DS18B20 : affectation incomplete ou bus muet");

  nvs.begin();
  Voie voies[NB_VOIES];
  for (std::size_t i = 0; i < NB_VOIES; ++i) voies[i] = voieParDefaut(static_cast<CodeVoie>(i));
  chargerEtalonnage(nvs, voies);
  capteurs->definirVoies(voies);
  const TableFluide* fluide = tableFluide(FLUIDE);
  if (fluide == nullptr) {
    Serial.printf("Fluide %s non tabule : R404A utilise par defaut, DIAGNOSTIC A VERIFIER\n", FLUIDE);
    fluide = &tableR404A();
  }
  // Seuil HP par défaut adapté au fluide ; une valeur réglée par l'admin (NVS) reste prioritaire.
  parametres.modifier("hp_max_bar", hpMaxRecommandee(*fluide));
  chargerParametres(nvs, parametres);
  admin.hashMdp = hacherMotDePasse(CF_MDP_ADMIN_INITIAL, admin.sel);

  if (!rtc.begin()) Serial.println("DS3231 absent");
  else if (rtc.lostPower()) rtc.adjust(DateTime(F(__DATE__), F(__TIME__)));
  sdPresente = SD.begin(CS_SD, SPI);
  ecran.begin(SSD1306_SWITCHCAPVCC, 0x3C);

  static ControleurDdf c(*capteurs, parametres, COURANT_NOMINAL_A, false, *fluide);
  controleur = &c;
  contacts = {{CF_CONTACT1_NOM, CF_CONTACT1_NUM, 1, true},
              {CF_CONTACT2_NOM, CF_CONTACT2_NUM, 2, std::string(CF_CONTACT2_NUM).size() > 0},
              {CF_CONTACT3_NOM, CF_CONTACT3_NUM, 3, std::string(CF_CONTACT3_NUM).size() > 0}};
  c.definirContacts(contacts);

  Serial2.begin(9600, SERIAL_8N1, 16, 17);
  modem.initialiser();
  configurerReseau();
  configurerWeb();
  Serial.println("CF-DDF real demarre");
}

void loop() {
  const long tMs = static_cast<long>(millis());
  modem.traiter(tMs);
  for (const SmsRecu& s : modem.smsRecus()) {
    if (acquittementValide(s, contacts)) {
      controleur->acquitter();
      historique.acquitter(maintenantUtc());
    } else if (demandeEtatValide(s, contacts)) {  // US-D3 : mesures à distance, sans internet
      modem.envoyerSms(s.numero, formaterSmsEtat(INSTALLATION, dernier.echantillon, dernier.derivees,
                                                  dernier.diagnostic, dernier.surete));
    }
  }

  if (tMs >= prochainCycleMs) {
    prochainCycleMs = tMs + CYCLE_DDF_MS;
    const long t = maintenantUtc();
    dernier = controleur->cycle(t);
    const EtatSignalisation sig = signalisation.evaluer(t, dernier.diagnostic, dernier.surete);
    digitalWrite(BROCHE_RELAIS,
                 niveauBrocheRelais(dernier.surete.couperCompresseur, LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
    tor.appliquerSorties(sig.buzzer, sig.voyant != Voyant::ETEINT);
    historique.traiter(t, dernier.diagnostic);
    for (const ActionSurete& a : journalSurete.traiter(t, dernier.surete)) Serial.print(JournalSurete::ligneCsv(a).c_str());
    traiterNotifications(dernier.notifications, dernier);
    ecrireJournal(dernier.ligneCsv);
    dernierJson = dernier.json.c_str();

    const TexteOled o = formaterOled(dernier.echantillon.m(CodeVoie::T_AMB), dernier.echantillon.m(CodeVoie::P_HP),
                                     dernier.echantillon.m(CodeVoie::P_BP), dernier.diagnostic, dernier.surete);
    ecran.clearDisplay();
    ecran.setTextColor(SSD1306_WHITE);
    for (std::size_t i = 0; i < OLED_LIGNES; ++i) {
      ecran.setCursor(0, static_cast<int16_t>(i * 16));
      ecran.print(o.lignes[i].c_str());
    }
    ecran.display();
  }

  if (diffuseur.doitDiffuser(tMs, false)) ws.textAll(dernierJson);
  ws.cleanupClients();
  dns.processNextRequest();

  superviseur.signalerVivante(tacheBoucle, tMs);
  if (superviseur.rafraichirWatchdog(tMs)) esp_task_wdt_reset();
  delay(10);
}

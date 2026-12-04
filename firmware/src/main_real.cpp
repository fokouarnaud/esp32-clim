// Point d'entrée de l'env `real` — ESP32-DevKitC V4 (clone 38 broches, WROOM-32).
// Assemblage uniquement : toute la logique (diagnostic, sûreté, alertes, journal, routes,
// pilotes DS18B20 / E-S tout-ou-rien / SIM800L) vit dans ddf_core et est testée sur PC.
//
// Brochage (AGENTS.md) : relais de coupure GPIO2 (NPN, actif haut), SPI 18/19/23,
// bus 1-Wire DS18B20 GPIO13, CS SD 27, I2C 21/22
// (DS3231 0x68, SSD1306 0x3C), UART2 16/17 (SIM800L), DHT11 GPIO4,
// ADC1 : HP 32, BP 33, I compresseur 34, I ventilateur 35, U secteur 36,
// buzzer GPIO25, voyant GPIO26, ILS de porte GPIO39 (VN), opto dégivrage GPIO14.
//
// Le MÊME fichier sert au banc velxio.dev (env `velxio`, -DCF_DDF_VELXIO) : seuls changent les
// blocs « #ifdef CF_DDF_VELXIO » — WiFi en station sur le réseau virtuel « Velxio-GUEST » (pas de
// point d'accès dans le simulateur), sondes reconnues par leur température (adresses ROM tirées
// par le simulateur), modules réels du catalogue velxio.dev à la place des SCT-013 / ZMPT101B
// (courant DFRobot SEN0098, tension Grove AC Voltage Sensor : ddf/hal/adc_banc_velxio), BP sur le
// transmetteur DFRobot SEN0257 (0-10 bar) ; HP sur un potentiomètre (aucun capteur > 10 bar),
// référence apprise sur le modèle sain et temps accéléré (1 cycle de 10 s toutes les 200 ms).
// Avec -DSCENARIO=n (0 = NORMAL, 1..10 = F1..F10), le contrôleur rejoue le scénario n du modèle
// R404A au lieu des capteurs, qui restent câblés.
#if __has_include("config_velxio.h")
#include "config_velxio.h"  // banc velxio.dev : généré par simulation/preparer_velxio.py
#endif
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
#include "ddf/surete/commande_console.h"
#include "ddf/acquisition/source_capteurs.h"
#include "ddf/surete/supervision.h"
#include "ddf/journal/surveillance_sd.h"
#include "ddf/journal/tampon_sd.h"
#include "hal_real/adaptateurs.h"
#ifdef CF_DDF_VELXIO
#include "ddf/acquisition/scenario.h"
#include "ddf/hal/adc_banc_velxio.h"
#endif

using namespace ddf;

namespace {

constexpr int BROCHE_RELAIS = 2;  // NPN (base 470 ohm) + 10 kohm base-masse + diode : repos au reset
constexpr int CS_SD = 27;
constexpr int BROCHE_DHT = 4;
#ifdef CF_DDF_VELXIO
constexpr long CYCLE_DDF_MS = 200;  // temps accéléré : 10 s simulées toutes les 200 ms
const char* const SSID_VELXIO = "Velxio-GUEST";  // réseau virtuel ouvert du simulateur
#else
constexpr long CYCLE_DDF_MS = 10000;
#endif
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
#ifdef CF_DDF_VELXIO
hal::AdcArduino adcBrut;
ConfigCapteurs configBanc() {
  ConfigCapteurs c;
  c.bp = TransmetteurPression{10.0f, 0.545f};  // DFRobot SEN0257 : 0,5-4,5 V pour 0-10 bar (modèle velxio.dev)
  return c;
}
const ConfigCapteurs kConfigBanc = configBanc();
AdcBancVelxio adc(adcBrut, modulesBancVelxio(BrochageReel(), kConfigBanc));
const ParametresScenario kModele;
long tSimule = 0;
#ifdef SCENARIO
SourceScenario rejeu(GenerateurScenario(static_cast<CodeDefaut>(SCENARIO), 2024, kModele));
#endif
#else
hal::AdcArduino adc;
#endif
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
// Acquittement reçu (page web : tâche réseau ; SMS « OK ») : le buzzer se tait au cycle suivant (US-D2).
volatile bool silenceDemande = false;
// US-C1 CA3 : levée du verrouillage de sûreté demandée sur place (page web admin ou console USB).
volatile bool rearmementDemande = false;
std::string ligneConsole;  // commande en cours de frappe sur la console USB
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

#ifdef CF_DDF_VELXIO
long maintenantUtc() { return tSimule; }  // horloge du scénario (le DS3231 reste câblé et lu)
#else
// DS3231 absent : rtc.now() renverrait toujours la même heure et figerait tout le DDF (confirmation
// de sûreté, anti-court-cycle, persistance). Horloge de secours : date de compilation + millis().
bool rtcPresent = false;
long baseSansRtc = 0;
long maintenantUtc() {
  if (rtcPresent) return static_cast<long>(rtc.now().unixtime());
  return baseSansRtc + static_cast<long>(millis() / 1000UL);
}
#endif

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
      silenceDemande = true;
    }
    r->send(code);
  });
  serveur.on("/api/rearmer", HTTP_POST, [](AsyncWebServerRequest* r) {
    const int code = acces(r, Methode::POST);  // admin uniquement (US-E4)
    if (code == 200) rearmementDemande = true;
    r->send(code);
  });
  serveur.on("/api/parametres", HTTP_POST, [](AsyncWebServerRequest* r) {
    if (!sessionValide(r)) {  // US-E4 : toute écriture sans session -> 401, avant tout autre contrôle
      r->send(401);
      return;
    }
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
#ifdef CF_DDF_VELXIO
  WiFi.mode(WIFI_STA);
  WiFi.begin("Velxio-GUEST");  // littéral : velxio.dev repère le réseau dans le texte de WiFi.begin()
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; ++i) delay(250);
  Serial.printf("WiFi %s : %s, tableau de bord http://%s/\n", SSID_VELXIO,
                WiFi.status() == WL_CONNECTED ? "connecte" : "absent", WiFi.localIP().toString().c_str());
  return;
#endif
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
  // Sortie au niveau bas dès sa configuration (registre de sortie à 0 après reset) ; le 10 kohm
  // de maintien tient IN bas avant cette ligne (relais au repos = compresseur autorisé).
  pinMode(BROCHE_RELAIS, OUTPUT);
  digitalWrite(BROCHE_RELAIS, niveauBrocheAuDemarrage(LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
  Wire.begin(21, 22);
  gpio.configurer(tor.brochage());  // buzzer et voyant éteints, entrées ILS / opto

  Serial.begin(115200);
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  esp_task_wdt_config_t wdt{static_cast<uint32_t>(DELAI_WATCHDOG_MS), 0, true};
  // Le cœur 3.x démarre normalement le watchdog de tâches (on le règle) ; s'il ne l'a pas fait
  // (CONFIG_ESP_TASK_WDT_INIT=n, cas de velxio.dev), on le démarre : US-C1 CA4 dans les deux cas.
  if (esp_task_wdt_reconfigure(&wdt) != ESP_OK) esp_task_wdt_init(&wdt);
#else
  esp_task_wdt_init(static_cast<uint32_t>(DELAI_WATCHDOG_MS / 1000), true);  // cœur 2.x (armoire, PlatformIO)
#endif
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
#ifdef CF_DDF_VELXIO
  {  // Le simulateur tire les adresses ROM : chaque sonde est reconnue par sa température.
    const GenerateurScenario sain(CodeDefaut::AUCUN, 7, kModele);
    const Echantillon e0 = sain.echantillon(3000);
    float attendues[5], lues[5];
    const CodeVoie ordre[5] = {CodeVoie::T_REF, CodeVoie::T_LIQ, CodeVoie::T_EVI, CodeVoie::T_ASP, CodeVoie::T_AMB};
    for (int v = 0; v < 5; ++v) attendues[v] = e0.m(ordre[v]).valeur;
    Ds18b20Bus bus(oneWire);
    bus.lancerConversion();
    delay(800);
    for (int i = 0; i < 5; ++i) {
      const Mesure m = bus.lire(affectation.sondes[i]);
      lues[i] = m.estValide() ? m.valeur : NAN;
    }
    AdresseOneWire trouvees[5];
    for (int i = 0; i < 5; ++i) trouvees[i] = affectation.sondes[i];
    if (affecterParTemperature(trouvees, lues, n, attendues, affectation))
      Serial.println("Sondes identifiees par leur temperature");
  }
#endif
#ifdef CF_DDF_VELXIO
  static SourceCapteurs source(oneWire, dht, adc, tor, affectation, BrochageReel(), kConfigBanc);
#else
  static SourceCapteurs source(oneWire, dht, adc, tor, affectation);
#endif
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

#ifndef CF_DDF_VELXIO
  rtcPresent = rtc.begin();
  baseSansRtc = static_cast<long>(DateTime(F(__DATE__), F(__TIME__)).unixtime());
  if (!rtcPresent) Serial.println("DS3231 absent : horloge de secours (date de compilation + millis)");
  else if (rtc.lostPower()) rtc.adjust(DateTime(F(__DATE__), F(__TIME__)));
#else
  if (!rtc.begin()) Serial.println("DS3231 absent");
  else if (rtc.lostPower()) rtc.adjust(DateTime(F(__DATE__), F(__TIME__)));
#endif
  sdPresente = SD.begin(CS_SD, SPI);
  if (sdPresente && !SD.exists("/log")) SD.mkdir("/log");  // carte neuve : dossier des CSV (US-F1)
  ecran.begin(SSD1306_SWITCHCAPVCC, 0x3C);

#if defined(CF_DDF_VELXIO) && defined(SCENARIO)
  static ControleurDdf c(rejeu, parametres, kModele.courantNominalA, false, *fluide);
  Serial.printf("Rejeu du scenario : %s (capteurs cables mais non utilises)\n",
                descriptionScenario(static_cast<CodeDefaut>(SCENARIO)));
#else
  static ControleurDdf c(*capteurs, parametres, COURANT_NOMINAL_A, false, *fluide);
#endif
  controleur = &c;
#ifdef CF_DDF_VELXIO
  {  // US-B1 : référence apprise sur 24 h simulées du modèle sain (pas 24 h d'armoire ici).
    const GenerateurScenario sain(CodeDefaut::AUCUN, 7, kModele);
    ApprentissageReference a;
    for (long t = 0; t <= 24L * 3600L; t += 10) {
      const Echantillon e = sain.echantillon(t);
      a.ajouter(t, extraireGrandeurs(e, calculerGrandeurs(e, sain.courantNominal())), t >= 300, false);
    }
    ReferenceSaine ref = referenceParDefaut();
    if (a.terminer(ref) == ResultatApprentissage::ACCEPTE) c.definirReference(ref);
  }
#endif
  contacts = {{CF_CONTACT1_NOM, CF_CONTACT1_NUM, 1, true},
              {CF_CONTACT2_NOM, CF_CONTACT2_NUM, 2, std::string(CF_CONTACT2_NUM).size() > 0},
              {CF_CONTACT3_NOM, CF_CONTACT3_NUM, 3, std::string(CF_CONTACT3_NUM).size() > 0}};
  c.definirContacts(contacts);

  Serial2.begin(9600, SERIAL_8N1, 16, 17);
  modem.initialiser();
  configurerReseau();
  configurerWeb();
#ifdef CF_DDF_VELXIO
  Serial.println("CF-DDF velxio demarre (meme firmware que l'armoire)");
#else
  Serial.println("CF-DDF real demarre");
#endif
}

void loop() {
  const long tMs = static_cast<long>(millis());
  modem.traiter(tMs);
  for (const SmsRecu& s : modem.smsRecus()) {
    if (acquittementValide(s, contacts)) {
      controleur->acquitter();
      historique.acquitter(maintenantUtc());
      silenceDemande = true;
    } else if (demandeEtatValide(s, contacts)) {  // US-D3 : mesures à distance, sans internet
      modem.envoyerSms(s.numero, formaterSmsEtat(INSTALLATION, dernier.echantillon, dernier.derivees,
                                                  dernier.diagnostic, dernier.surete));
    }
  }

  while (Serial.available() > 0) {  // console USB : REARMER, SILENCE
    const char c = static_cast<char>(Serial.read());
    if (c != '\n') {
      if (ligneConsole.size() < 32) ligneConsole += c;
      continue;
    }
    switch (lireCommandeConsole(ligneConsole)) {
      case CommandeConsole::REARMER: rearmementDemande = true; break;
      case CommandeConsole::SILENCE: silenceDemande = true; break;
      case CommandeConsole::AUCUNE: break;
    }
    ligneConsole.clear();
  }

  if (tMs >= prochainCycleMs) {
    prochainCycleMs = tMs + CYCLE_DDF_MS;
#ifdef CF_DDF_VELXIO
    tSimule += 10;
#endif
    const long t = maintenantUtc();
    if (rearmementDemande) {
      rearmementDemande = false;
      controleur->reamorcerSurete();
      Serial.println("Rearmement manuel : verrouillage leve (la surete reste maitre)");
    }
    dernier = controleur->cycle(t);
    if (silenceDemande) {
      silenceDemande = false;
      Serial.println("Buzzer en silence 30 min (voyant maintenu)");
      signalisation.couperBuzzer(t);
    }
    const EtatSignalisation sig = signalisation.evaluer(t, dernier.diagnostic, dernier.surete);
    digitalWrite(BROCHE_RELAIS,
                 niveauBrocheRelais(dernier.surete.couperCompresseur, LogiqueRelais::ACTIF_HAUT) ? HIGH : LOW);
    tor.appliquerSorties(sig.buzzer, sig.voyant != Voyant::ETEINT);
    historique.traiter(t, dernier.diagnostic);
    for (const ActionSurete& a : journalSurete.traiter(t, dernier.surete)) Serial.print(JournalSurete::ligneCsv(a).c_str());
    traiterNotifications(dernier.notifications, dernier);
    ecrireJournal(dernier.ligneCsv);
    dernierJson = dernier.json.c_str();
    {  // Moniteur série (banc velxio.dev et console USB de l'armoire) : une ligne par minute et à
       // chaque changement d'état ; -999 = voie invalide.
      static EtatDiagnostic etatPrec = EtatDiagnostic::AUCUN;
      static CodeDefaut defautPrec = CodeDefaut::AUCUN;
      static long minutePrec = -1;  // t n'est pas forcément multiple du cycle (horloge réelle)
      if (dernier.diagnostic.etat != etatPrec || dernier.diagnostic.defaut != defautPrec || t / 60 != minutePrec) {
        minutePrec = t / 60;
        const Defaut* d = catalogueDefaut(dernier.diagnostic.defaut);
        auto v = [](const Mesure& m) { return m.estValide() ? m.valeur : -999.0f; };
        const Echantillon& e = dernier.echantillon;
        Serial.printf("t=%lds etat=%s defaut=%s T_AMB=%.1f HP=%.2f BP=%.2f SH=%.1f I=%.2f U=%.0f porte=%.0f degiv=%.0f relais=%s\n", t,
                      texteEtatDiagnostic(dernier.diagnostic.etat), d != nullptr ? d->codeTexte : "-",
                      v(e.m(CodeVoie::T_AMB)), v(e.m(CodeVoie::P_HP)), v(e.m(CodeVoie::P_BP)),
                      v(dernier.derivees.surchauffe), v(e.m(CodeVoie::I_CMP)), v(e.m(CodeVoie::U_SEC)),
                      v(e.m(CodeVoie::PORTE)), v(e.m(CodeVoie::DEGIV)),
                      !dernier.surete.couperCompresseur ? "OK"
                      : dernier.surete.verrouille   ? "COUPE_VERROUILLE (3 coupures/h : taper REARMER)"
                                                    : "COUPE");
      }
      etatPrec = dernier.diagnostic.etat;
      defautPrec = dernier.diagnostic.defaut;
    }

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

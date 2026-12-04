// Source de mesures de l'env `real` (US-A1) : assemble les 14 voies à partir des pilotes.
// Brochage ESP32-DevKitC V4 38 broches (AGENTS.md) : ADC1 uniquement (WiFi actif).
#pragma once

#include "ddf/hal/bus.h"
#include "ddf/acquisition/capteurs.h"
#include "ddf/controleur.h"
#include "ddf/acquisition/ds18b20.h"
#include "ddf/acquisition/tor.h"

namespace ddf {

// Adresses ROM des 5 DS18B20, dans l'ordre T_REF, T_LIQ, T_EVI, T_ASP, T_AMB
// (relevées à l'installation : une sonde à la fois sur le bus, adresse étiquetée sur le câble).
struct AffectationSondes {
  AdresseOneWire sondes[5];
};

// Simulation uniquement : le simulateur attribue lui-même les adresses ROM. On range les 5 sondes
// découvertes sur les voies T_REF..T_AMB en minimisant l'écart total entre leur température et la
// valeur attendue (point sain) : équivalent du relevé « une sonde à la fois » sur l'armoire.
// false si n != 5 ou si une température est invalide (affectation inchangée).
bool affecterParTemperature(const AdresseOneWire trouvees[5], const float temperatures[5], int n,
                            const float attendues[5], AffectationSondes& a);

struct BrochageReel {
  int brocheOneWire = 13;  // bus 1-Wire des DS18B20, tirage 4,7 kohm vers 3,3 V
  int adcHp = 32;
  int adcBp = 33;
  int adcICmp = 34;
  int adcIVev = 35;
  int adcUSec = 36;  // VP
  int adcPorte = 39;  // VN : ILS de porte lu en tension (ADC1_CH3)
};

struct ConfigCapteurs {
  // Pont 10 kohm / 12 kohm (rapport 0,545) : 4,5 V -> 2,45 V et 0,5 V -> 0,27 V, dans la plage
  // de précision de l'ADC ESP32 à 11 dB (150-2450 mV, documentation Espressif).
  TransmetteurPression hp{34.5f, 0.545f};  // 0-500 psi
  TransmetteurPression bp{10.3f, 0.545f};  // 0-150 psi
  float coefICmp = 0.0081f;  // A par code ADC (SCT-013-030, à étalonner)
  float coefIVev = 0.0016f;  // A par code ADC (SCT-013-005, à étalonner)
  float coefUSec = 0.41f;    // V par code ADC (ZMPT101B, à étalonner)
  // ZMPT101B alimenté en 3,3 V : sortie centrée sur ~1,65 V (code ~2000 à 11 dB). Hors de
  // 0,9-2,5 V de moyenne, le module est débranché ou non alimenté -> U_SEC invalide (F10).
  FenetreAlternatif milieuUSec{1100, 3000};
  // SCT-013 : sortie centrée sur le point milieu du pont 15 k / 10 k (~1,3 V, code ~1640 à 11 dB).
  // Hors de 0,8-2,1 V de moyenne, pince ou pont absent -> I_CMP / I_VEV invalides (F10), jamais 0 A.
  FenetreAlternatif milieuICmp{1000, 2600};
  FenetreAlternatif milieuIVev{1000, 2600};
  // Sous 80 V l'alimentation HLK-10M05 (entrée 100-240 V AC) ne tient plus l'ESP32 : une lecture
  // plus basse ne peut venir que du capteur ; la sous-tension réelle (U_MIN 150-210 V) reste mesurée.
  float uPlausibleMinV = 80.0f;
  // Transmetteur de pression : avec le tirage interne (~45 kohm) vers la masse, une entrée reliée
  // garde au moins ~0,24 V (0 bar : 0,5 V x 0,545, un peu abaissé) ; en dessous de ce seuil, entrée
  // en l'air (transmetteur absent, carte nue) -> P_HP / P_BP invalides (F10).
  float vEntreeEnLAirMax = 0.10f;
  // ILS de porte (GPIO39) : 10 k vers 3,3 V et ILS + 10 k vers la masse CÔTÉ ILS (câble 3 fils),
  // 100 k vers la masse côté carte. Fermée ~1,57 V ; ouverte ~3,0 V ; câble absent ou coupé ~0 V.
  float vPorteAbsenteMax = 0.5f;   // en dessous : PORTE invalide (F10)
  float vPorteOuverteMin = 2.3f;   // au-dessus : porte ouverte
  // Dégivrage électrique : plusieurs par jour (minuterie). Aucun vu depuis 24 h : opto non raccordé
  // côté 230 V, ou minuterie en panne -> DEGIV invalide (F10, à contrôler sur place).
  long degivrageMaxAbsentS = 24L * 3600L;
  std::size_t nEchantillonsRms = 200;
  unsigned periodeEchantillonUs = 200;  // 200 x 200 µs = 40 ms = 2 périodes à 50 Hz
};

class SourceCapteurs : public SourceMesures {
 public:
  SourceCapteurs(BusOneWire& oneWire, LecteurDht& dht, EntreeAnalogique& adc, EsTor& tor,
                 const AffectationSondes& sondes, const BrochageReel& b = BrochageReel(),
                 const ConfigCapteurs& c = ConfigCapteurs());

  // Lance la 1re conversion ; false si aucune sonde ne répond ou si une adresse est invalide
  // (les voies restent lues : une sonde absente donne une mesure invalide -> F10).
  bool initialiser();
  void definirVoies(const Voie voies[NB_VOIES]);  // étalonnage chargé depuis la NVS
  Echantillon lire(long t) override;

 private:
  Mesure efficace(int broche, float coefficient, const FenetreAlternatif& milieu);
  Mesure tension(int broche);

  Ds18b20Bus sondes_;
  AffectationSondes affectation_;
  LecteurDht& dht_;
  EntreeAnalogique& adc_;
  EsTor& tor_;
  BrochageReel b_;
  ConfigCapteurs c_;
  Voie voies_[NB_VOIES];
  bool premiereLecture_ = true;
  long dernierDegivrage_ = 0;  // dernier dégivrage vu (ou 1re lecture)
};

}  // namespace ddf

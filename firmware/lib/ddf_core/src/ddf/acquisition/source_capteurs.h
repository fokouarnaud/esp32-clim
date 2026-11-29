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
};

struct ConfigCapteurs {
  // Pont 10 kohm / 12 kohm (rapport 0,545) : 4,5 V -> 2,45 V et 0,5 V -> 0,27 V, dans la plage
  // de précision de l'ADC ESP32 à 11 dB (150-2450 mV, documentation Espressif).
  TransmetteurPression hp{34.5f, 0.545f};  // 0-500 psi
  TransmetteurPression bp{10.3f, 0.545f};  // 0-150 psi
  float coefICmp = 0.0081f;  // A par code ADC (SCT-013-030, à étalonner)
  float coefIVev = 0.0016f;  // A par code ADC (SCT-013-005, à étalonner)
  float coefUSec = 0.41f;    // V par code ADC (ZMPT101B, à étalonner)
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
  Mesure efficace(int broche, float coefficient);

  Ds18b20Bus sondes_;
  AffectationSondes affectation_;
  LecteurDht& dht_;
  EntreeAnalogique& adc_;
  EsTor& tor_;
  BrochageReel b_;
  ConfigCapteurs c_;
  Voie voies_[NB_VOIES];
};

}  // namespace ddf

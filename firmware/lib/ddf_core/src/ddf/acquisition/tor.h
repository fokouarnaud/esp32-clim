// Entrées / sorties tout-ou-rien directement sur l'ESP32 (US-D2, US-B2 CA4).
// Remplace l'expandeur PCF8574 : depuis le passage aux DS18B20 (un seul fil, GPIO13), il reste
// assez de GPIO libres, et un composant de moins est à trouver sur le marché.
// Brochage ESP32-DevKitC V4 (AGENTS.md) :
//   GPIO25 buzzer (via transistor NPN si > 20 mA), GPIO26 voyant (LED + résistance) : ACTIFS HAUT.
//   GPIO39 (VN, entrée seule, sans tirage interne) : ILS de porte, tirage 10 kohm vers 3,3 V
//     externe ; contact fermé = porte fermée = 0 ; 1 = porte OUVERTE ou fil coupé (sûr : alerte).
//   GPIO14 : opto PC817 (collecteur vers la broche, tirage 10 kohm) ; 0 = résistance de
//     dégivrage alimentée.
#pragma once

#include "ddf/hal/bus.h"

namespace ddf {

struct BrochageTor {
  int buzzer = 25;
  int voyant = 26;
  int porte = 39;
  int degivrage = 14;
};

struct EntreesTor {
  bool porteOuverte;
  bool degivrage;
};

class EsTor {
 public:
  explicit EsTor(BrochesNumeriques& broches, const BrochageTor& b = BrochageTor());
  void appliquerSorties(bool buzzer, bool voyant);
  EntreesTor lireEntrees();
  const BrochageTor& brochage() const { return b_; }

 private:
  BrochesNumeriques& broches_;
  BrochageTor b_;
};

}  // namespace ddf

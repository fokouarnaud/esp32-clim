// Entrées / sorties tout-ou-rien directement sur l'ESP32 (US-D2, US-B2 CA4).
// Remplace l'expandeur PCF8574 : depuis le passage aux DS18B20 (un seul fil, GPIO13), il reste
// assez de GPIO libres, et un composant de moins est à trouver sur le marché.
// Brochage ESP32-DevKitC V4 (AGENTS.md) :
//   GPIO25 buzzer (via transistor NPN si > 20 mA), GPIO26 voyant (LED + résistance) : ACTIFS HAUT.
//   GPIO39 (VN) : ILS de porte, lu en TENSION par SourceCapteurs (3 niveaux, absent = invalide).
//   GPIO14 : opto PC817 (collecteur vers la broche, tirage 10 kohm placé CÔTÉ OPTO) ; 0 = résistance
//     de dégivrage alimentée. Opto retiré : la broche en l'air suit le tirage interne imposé ;
//     lue au tirage bas puis haut, elle change -> entrée non branchée (DEGIV invalide, F10).
#pragma once

#include "ddf/hal/bus.h"

namespace ddf {

struct BrochageTor {
  int buzzer = 25;
  int voyant = 26;
  int degivrage = 14;
};

struct EntreesTor {
  bool degivrage;
  bool degivrageBranche;  // false : opto absent (GPIO14 en l'air)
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

// Expandeur PCF8574 (I2C) : sorties buzzer/voyant, entrées porte/dégivrage. US-D2, US-B2 CA4.
// Le relais de coupure N'EST PAS ici : il est sur une GPIO de l'ESP32 via transistor NPN
// (10 kohm base-masse, diode de roue libre) pour un fail-safe garanti par le matériel au reset
// (un état haut du PCF8574 en 3,3 V ne désactive pas sûrement un module relais 5 V).
// Brochage :
//   P0 libre (laissée à 1).
//   P1 buzzer, P2 voyant : sorties ACTIVES À L'ÉTAT BAS (le PCF8574 démarre tout à 1 = repos).
//   P3 ILS de porte (contact fermé = porte fermée, vers GND) : bit 1 = porte OUVERTE ou fil coupé.
//   P4 opto PC817 dégivrage (transistor passant = résistance alimentée) : bit 0 = dégivrage actif.
//   P5-P7 inutilisées (laissées à 1 = entrées).
#pragma once

#include <cstdint>

#include "ddf/bus.h"

namespace ddf {

namespace pcf8574 {
constexpr std::uint8_t ADRESSE_DEFAUT = 0x20;
constexpr std::uint8_t BIT_BUZZER = 0x02;
constexpr std::uint8_t BIT_VOYANT = 0x04;
constexpr std::uint8_t BIT_PORTE = 0x08;
constexpr std::uint8_t BIT_DEGIVRAGE = 0x10;
constexpr std::uint8_t MASQUE_ENTREES = 0xF8;  // P3-P7 à 1 (entrées quasi-bidirectionnelles)
}  // namespace pcf8574

struct EntreesTor {
  bool porteOuverte;
  bool degivrage;
};

class Pcf8574Es {
 public:
  explicit Pcf8574Es(BusI2c& bus, std::uint8_t adresse = pcf8574::ADRESSE_DEFAUT);

  bool initialiser();  // tout au repos ; false si le composant ne répond pas
  bool appliquerSorties(bool buzzer, bool voyant);
  bool lireEntrees(EntreesTor& e);

 private:
  BusI2c& bus_;
  std::uint8_t adresse_;
};

}  // namespace ddf

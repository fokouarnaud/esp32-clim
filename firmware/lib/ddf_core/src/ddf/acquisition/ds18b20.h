// Pilote DS18B20 (sondes étanches 1-Wire, 3 fils, alimentation externe) — US-A1.
// Les 5 sondes partagent un seul bus (tirage 4,7 kohm vers 3,3 V) ; chacune est identifiée par
// son adresse ROM 64 bits (famille 0x28 + numéro de série + CRC8 Dallas/Maxim).
// Résolution 12 bits : 0,0625 °C ; conversion 750 ms -> on lance la conversion à la fin d'un
// cycle et on lit au cycle suivant.
#pragma once

#include <cstddef>
#include <cstdint>

#include "ddf/hal/bus.h"
#include "ddf/modele/modele.h"

namespace ddf {

namespace ds18b20 {
constexpr std::uint8_t FAMILLE = 0x28;
constexpr std::uint8_t SKIP_ROM = 0xCC;
constexpr std::uint8_t MATCH_ROM = 0x55;
constexpr std::uint8_t CONVERT_T = 0x44;
constexpr std::uint8_t READ_SCRATCHPAD = 0xBE;
constexpr std::int16_t BRUT_MISE_SOUS_TENSION = 0x0550;  // 85,0 °C : valeur au démarrage
}  // namespace ds18b20

struct AdresseOneWire {
  std::uint8_t o[8];
};

// CRC8 Dallas/Maxim (polynôme x^8 + x^5 + x^4 + 1).
std::uint8_t crc8Maxim(const std::uint8_t* donnees, std::size_t n);

// Famille 0x28 et CRC de l'adresse corrects.
bool adresseDs18b20Valide(const AdresseOneWire& a);

class Ds18b20Bus {
 public:
  explicit Ds18b20Bus(BusOneWire& bus);

  // Lance la conversion sur toutes les sondes à la fois ; false si aucune sonde ne répond.
  bool lancerConversion();

  // Lit la dernière conversion de la sonde `a` : invalide si absente, CRC faux ou 85,0 °C au démarrage.
  Mesure lire(const AdresseOneWire& a);

 private:
  BusOneWire& bus_;
};

}  // namespace ddf

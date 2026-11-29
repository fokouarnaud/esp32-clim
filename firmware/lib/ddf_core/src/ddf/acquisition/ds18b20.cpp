#include "ddf/acquisition/ds18b20.h"

namespace ddf {

using namespace ds18b20;

std::uint8_t crc8Maxim(const std::uint8_t* donnees, std::size_t n) {
  std::uint8_t crc = 0;
  for (std::size_t i = 0; i < n; ++i) {
    std::uint8_t octet = donnees[i];
    for (int b = 0; b < 8; ++b) {
      const bool melange = (crc ^ octet) & 0x01;
      crc >>= 1;
      if (melange) crc ^= 0x8C;
      octet >>= 1;
    }
  }
  return crc;
}

bool adresseDs18b20Valide(const AdresseOneWire& a) {
  return a.o[0] == FAMILLE && crc8Maxim(a.o, 7) == a.o[7];
}

Ds18b20Bus::Ds18b20Bus(BusOneWire& bus) : bus_(bus) {}

bool Ds18b20Bus::lancerConversion() {
  if (!bus_.reinitialiser()) return false;
  bus_.ecrireOctet(SKIP_ROM);
  bus_.ecrireOctet(CONVERT_T);
  return true;
}

Mesure Ds18b20Bus::lire(const AdresseOneWire& a) {
  if (!bus_.reinitialiser()) return mesureInvalide();
  bus_.ecrireOctet(MATCH_ROM);
  for (std::uint8_t o : a.o) bus_.ecrireOctet(o);
  bus_.ecrireOctet(READ_SCRATCHPAD);
  std::uint8_t sp[9];
  for (std::uint8_t& o : sp) o = bus_.lireOctet();
  if (crc8Maxim(sp, 8) != sp[8]) return mesureInvalide();  // sonde absente (0xFF) ou parasite
  const std::int16_t brut = static_cast<std::int16_t>((sp[1] << 8) | sp[0]);
  if (brut == BRUT_MISE_SOUS_TENSION) return mesureInvalide();
  return Mesure{static_cast<float>(brut) / 16.0f, Qualite::OK};
}

}  // namespace ddf

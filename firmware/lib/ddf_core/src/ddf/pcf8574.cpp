#include "ddf/pcf8574.h"

namespace ddf {

using namespace pcf8574;

Pcf8574Es::Pcf8574Es(BusI2c& bus, std::uint8_t adresse) : bus_(bus), adresse_(adresse) {}

bool Pcf8574Es::initialiser() {
  const std::uint8_t repos = 0xFF;  // sorties actives bas au repos + entrées à 1
  return bus_.ecrire(adresse_, &repos, 1);
}

bool Pcf8574Es::appliquerSorties(bool couperCompresseur, bool buzzer, bool voyant) {
  std::uint8_t octet = 0xFF;
  if (couperCompresseur) octet &= static_cast<std::uint8_t>(~BIT_RELAIS);
  if (buzzer) octet &= static_cast<std::uint8_t>(~BIT_BUZZER);
  if (voyant) octet &= static_cast<std::uint8_t>(~BIT_VOYANT);
  octet |= MASQUE_ENTREES;
  return bus_.ecrire(adresse_, &octet, 1);
}

bool Pcf8574Es::lireEntrees(EntreesTor& e) {
  std::uint8_t octet = 0;
  if (!bus_.lire(adresse_, &octet, 1)) return false;
  e.porteOuverte = (octet & BIT_PORTE) != 0;
  e.degivrage = (octet & BIT_DEGIVRAGE) == 0;
  return true;
}

}  // namespace ddf

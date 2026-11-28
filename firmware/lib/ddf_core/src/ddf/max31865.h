// Pilote MAX31865 (convertisseur PT100 -> SPI) — US-A1 CA2/CA4.
// Configuration : PT100 3 fils, Vbias, conversion automatique, filtre 50 Hz (réseau camerounais).
#pragma once

#include <cstdint>

#include "ddf/bus.h"
#include "ddf/capteurs.h"
#include "ddf/modele.h"

namespace ddf {

namespace max31865 {
constexpr std::uint8_t REG_CONFIG = 0x00;
constexpr std::uint8_t REG_RTD_MSB = 0x01;
constexpr std::uint8_t REG_FAUTE = 0x07;
constexpr std::uint8_t ECRITURE = 0x80;
constexpr std::uint8_t CFG_VBIAS = 0x80;
constexpr std::uint8_t CFG_AUTO = 0x40;
constexpr std::uint8_t CFG_3FILS = 0x10;
constexpr std::uint8_t CFG_EFFACER_FAUTE = 0x02;
constexpr std::uint8_t CFG_50HZ = 0x01;
constexpr std::uint8_t CONFIG_PT100_3FILS_50HZ = CFG_VBIAS | CFG_AUTO | CFG_3FILS | CFG_50HZ;
}  // namespace max31865

struct LectureRtd {
  Mesure temperature;    // °C, invalide si faute
  std::uint8_t faute;    // registre de faute (0 si aucune)
};

class Max31865 {
 public:
  Max31865(BusSpi& bus, int cs, float rRef = MAX31865_RREF);

  // Écrit la configuration puis la relit : false si le module ne répond pas (absent, câblage).
  bool initialiser();

  // Lit la sonde ; en cas de faute, lit le registre de faute puis l'efface.
  LectureRtd lire();

 private:
  void ecrireRegistre(std::uint8_t reg, std::uint8_t valeur);
  void lireRegistres(std::uint8_t reg, std::uint8_t* sortie, std::size_t n);

  BusSpi& bus_;
  int cs_;
  float rRef_;
};

}  // namespace ddf

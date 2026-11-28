#include "ddf/max31865.h"

#include <cmath>

namespace ddf {

using namespace max31865;

Max31865::Max31865(BusSpi& bus, int cs, float rRef) : bus_(bus), cs_(cs), rRef_(rRef) {}

void Max31865::ecrireRegistre(std::uint8_t reg, std::uint8_t valeur) {
  const std::uint8_t tx[2] = {static_cast<std::uint8_t>(reg | ECRITURE), valeur};
  std::uint8_t rx[2] = {0, 0};
  bus_.transferer(cs_, tx, rx, 2);
}

void Max31865::lireRegistres(std::uint8_t reg, std::uint8_t* sortie, std::size_t n) {
  std::uint8_t tx[4] = {reg, 0, 0, 0};
  std::uint8_t rx[4] = {0, 0, 0, 0};
  bus_.transferer(cs_, tx, rx, n + 1);
  for (std::size_t i = 0; i < n; ++i) sortie[i] = rx[i + 1];
}

bool Max31865::initialiser() {
  ecrireRegistre(REG_CONFIG, CONFIG_PT100_3FILS_50HZ);
  std::uint8_t relu = 0;
  lireRegistres(REG_CONFIG, &relu, 1);
  return relu == CONFIG_PT100_3FILS_50HZ;
}

LectureRtd Max31865::lire() {
  std::uint8_t rtd[2] = {0, 0};
  lireRegistres(REG_RTD_MSB, rtd, 2);
  const std::uint16_t registre = static_cast<std::uint16_t>((rtd[0] << 8) | rtd[1]);
  if (registre & 0x0001u) {
    std::uint8_t faute = 0;
    lireRegistres(REG_FAUTE, &faute, 1);
    ecrireRegistre(REG_CONFIG, CONFIG_PT100_3FILS_50HZ | CFG_EFFACER_FAUTE);
    return LectureRtd{mesureInvalide(), faute};
  }
  const float t = pt100Temperature(max31865Resistance(registre, rRef_));
  return LectureRtd{std::isfinite(t) ? Mesure{t, Qualite::OK} : mesureInvalide(), 0};
}

}  // namespace ddf

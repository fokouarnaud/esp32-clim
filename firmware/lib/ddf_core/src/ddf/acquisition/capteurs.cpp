#include "ddf/acquisition/capteurs.h"

#include <cmath>

namespace ddf {

namespace {

constexpr float V_CAPTEUR_MIN = 0.5f;
constexpr float V_CAPTEUR_MAX = 4.5f;
constexpr float V_FIL_COUPE = 0.4f;
constexpr float V_COURT_CIRCUIT = 4.6f;

}  // namespace

float pressionDepuisTensionAdc(const TransmetteurPression& t, float vAdc) {
  if (!std::isfinite(vAdc) || t.rapportDiviseur <= 0.0f) return NAN;
  const float v = vAdc / t.rapportDiviseur;
  if (v < V_FIL_COUPE || v > V_COURT_CIRCUIT) return NAN;
  const float vBornee = std::fmin(std::fmax(v, V_CAPTEUR_MIN), V_CAPTEUR_MAX);
  return (vBornee - V_CAPTEUR_MIN) / (V_CAPTEUR_MAX - V_CAPTEUR_MIN) * t.pMaxBar;
}

float valeurEfficace(const std::uint16_t* echantillons, std::size_t n, float coefficient) {
  if (echantillons == nullptr || n < 2) return NAN;
  double somme = 0.0;
  for (std::size_t i = 0; i < n; ++i) somme += echantillons[i];
  const double moyenne = somme / static_cast<double>(n);
  double carres = 0.0;
  for (std::size_t i = 0; i < n; ++i) {
    const double d = echantillons[i] - moyenne;
    carres += d * d;
  }
  return static_cast<float>(std::sqrt(carres / static_cast<double>(n)) * coefficient);
}

}  // namespace ddf

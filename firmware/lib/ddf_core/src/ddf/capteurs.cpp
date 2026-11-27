#include "ddf/capteurs.h"

#include <cmath>

namespace ddf {

namespace {

// Coefficients IEC 60751.
constexpr double A = 3.9083e-3;
constexpr double B = -5.775e-7;
constexpr double C = -4.183e-12;
constexpr double R_MIN = 18.52;   // -200 °C
constexpr double R_MAX = 390.48;  // +850 °C

double resistanceCvd(double t) {
  double r = 1.0 + A * t + B * t * t;
  if (t < 0.0) r += C * (t - 100.0) * t * t * t;
  return PT100_R0 * r;
}

constexpr float V_CAPTEUR_MIN = 0.5f;
constexpr float V_CAPTEUR_MAX = 4.5f;
constexpr float V_FIL_COUPE = 0.4f;
constexpr float V_COURT_CIRCUIT = 4.6f;

}  // namespace

float max31865Resistance(std::uint16_t registreRtd, float rRef) {
  if (registreRtd & 0x0001u) return NAN;
  return static_cast<float>(registreRtd >> 1) / 32768.0f * rRef;
}

float pt100Temperature(float resistanceOhm) {
  const double r = resistanceOhm;
  if (!std::isfinite(r) || r < R_MIN || r > R_MAX) return NAN;
  // Inverse exacte de la partie quadratique (exacte pour t >= 0).
  double t = (-A + std::sqrt(A * A - 4.0 * B * (1.0 - r / PT100_R0))) / (2.0 * B);
  // Sous 0 °C, le terme en C impose quelques itérations de Newton.
  for (int i = 0; i < 5 && t < 0.0; ++i) {
    const double h = 1e-3;
    const double f = resistanceCvd(t) - r;
    const double df = (resistanceCvd(t + h) - resistanceCvd(t - h)) / (2.0 * h);
    t -= f / df;
  }
  return static_cast<float>(t);
}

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

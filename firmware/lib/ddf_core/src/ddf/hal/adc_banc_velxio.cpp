#include "ddf/hal/adc_banc_velxio.h"

#include <algorithm>
#include <cmath>
#include <utility>

namespace ddf {

namespace {
constexpr float CODE_MAX = 4095.0f;
constexpr float DEUX_PI = 6.28318530718f;
// Lois des modèles velxio.dev (fiches DFRobot SEN0098-V2 et Seeed 101991032).
constexpr float COURANT_ZERO_V = 510.0f * 5.0f / 1024.0f + 0.04f * 0.34f;  // étalonnage du wiki DFRobot
constexpr float COURANT_V_PAR_A = 0.04f;
constexpr float TENSION_ZERO_V = 0.15f;
constexpr float TENSION_V_PAR_V = 0.009f;
constexpr float SEUIL_BRANCHE_V = 0.05f;
}  // namespace

constexpr float AdcBancVelxio::MILIEU;  // définitions requises en C++14 (env native)
constexpr float AdcBancVelxio::AMPLITUDE_MAX;
constexpr float AdcBancVelxio::FREQUENCE_HZ;

std::vector<ModuleAlternatifVelxio> modulesBancVelxio(const BrochageReel& b, const ConfigCapteurs& c) {
  return {{b.adcICmp, COURANT_ZERO_V, COURANT_V_PAR_A, SEUIL_BRANCHE_V, c.coefICmp},
          {b.adcIVev, COURANT_ZERO_V, COURANT_V_PAR_A, SEUIL_BRANCHE_V, c.coefIVev},
          {b.adcUSec, TENSION_ZERO_V, TENSION_V_PAR_V, SEUIL_BRANCHE_V, c.coefUSec}};
}

AdcBancVelxio::AdcBancVelxio(EntreeAnalogique& brut, std::vector<ModuleAlternatifVelxio> modules)
    : brut_(brut), modules_(std::move(modules)) {}

void AdcBancVelxio::echantillonner(int broche, std::uint16_t* sortie, std::size_t n, unsigned periodeUs) {
  const auto m = std::find_if(modules_.begin(), modules_.end(),
                              [broche](const ModuleAlternatifVelxio& x) { return x.broche == broche; });
  if (m == modules_.end()) {
    brut_.echantillonner(broche, sortie, n, periodeUs);
    return;
  }
  const float v = brut_.lireVolts(broche);
  if (!(v >= m->voltsBranche)) {  // module débranché : entrée à la masse, comme un capteur absent
    for (std::size_t i = 0; i < n; ++i) sortie[i] = 0;
    return;
  }
  const float efficace = std::max(0.0f, (v - m->voltsAZero) / m->voltsParUnite);
  const float amplitude = std::min(AMPLITUDE_MAX, efficace * std::sqrt(2.0f) / m->coefficient);
  for (std::size_t i = 0; i < n; ++i) {
    const float t = static_cast<float>(i) * static_cast<float>(periodeUs) * 1e-6f;
    const float code = MILIEU + amplitude * std::sin(DEUX_PI * FREQUENCE_HZ * t);
    sortie[i] = static_cast<std::uint16_t>(std::lround(std::min(CODE_MAX - 1.0f, std::max(1.0f, code))));
  }
}

}  // namespace ddf

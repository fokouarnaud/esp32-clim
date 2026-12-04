#pragma once
// Banc velxio.dev (US-G1/G3). velxio.dev n'a ni pince SCT-013 ni module ZMPT101B ; le banc utilise
// des modules réels de son catalogue, branchés sur les MÊMES entrées ADC1 :
//   I_CMP, I_VEV : DFRobot Gravity Analog Current Sensor 50 A (SEN0098), 40 mV/A autour de VCC/2 ;
//   U_SEC        : Seeed Grove AC Voltage Sensor (MCP6002), 0,15 V + 9 mV par volt efficace.
// Leur sortie simulée est un niveau CONTINU image de la valeur efficace. Ce décorateur de la HAL le
// convertit en signal 50 Hz centré sur le point milieu, de même valeur efficace avec les coefficients
// de l'armoire : le cœur (valeur efficace, plausibilité de U_SEC, F9, I_MAX) reste celui de l'armoire.
// Utilisé seulement par l'env `velxio`.
#include <cstddef>
#include <cstdint>
#include <vector>

#include "ddf/acquisition/source_capteurs.h"
#include "ddf/hal/bus.h"

namespace ddf {

struct ModuleAlternatifVelxio {
  int broche;
  float voltsAZero;      // sortie du module pour une valeur efficace nulle
  float voltsParUnite;   // pente (V par A ou par V efficace)
  float voltsBranche;    // en dessous : module débranché ou non alimenté (sortie à 0 V)
  float coefficient;     // coefficient de l'armoire (unité par code ADC), ConfigCapteurs
};

// Les trois modules du banc, sur le brochage et avec les coefficients de l'armoire.
std::vector<ModuleAlternatifVelxio> modulesBancVelxio(const BrochageReel& b, const ConfigCapteurs& c);

class AdcBancVelxio : public EntreeAnalogique {
 public:
  static constexpr float MILIEU = 1638.0f;          // codes : point milieu 1,32 V (pont 15 k / 10 k)
  static constexpr float AMPLITUDE_MAX = 1600.0f;   // codes crête au plus (jamais d'écrêtage)
  static constexpr float FREQUENCE_HZ = 50.0f;

  AdcBancVelxio(EntreeAnalogique& brut, std::vector<ModuleAlternatifVelxio> modules);

  std::uint16_t lireBrut(int broche) override { return brut_.lireBrut(broche); }
  float lireVolts(int broche) override { return brut_.lireVolts(broche); }
  float lireVoltsTireBas(int broche) override { return brut_.lireVoltsTireBas(broche); }
  void echantillonner(int broche, std::uint16_t* sortie, std::size_t n, unsigned periodeUs) override;

 private:
  EntreeAnalogique& brut_;
  std::vector<ModuleAlternatifVelxio> modules_;
};

}  // namespace ddf

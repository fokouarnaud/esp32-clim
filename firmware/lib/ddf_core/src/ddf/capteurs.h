// Conversions capteurs (partie logique des pilotes) — US-A1 CA2/CA3/CA4.
// Les pilotes `real` lisent les registres / l'ADC ; ces fonctions pures convertissent et valident.
#pragma once

#include <cstddef>
#include <cstdint>

namespace ddf {

// --- PT100 / MAX31865 ------------------------------------------------------------
constexpr float PT100_R0 = 100.0f;
constexpr float MAX31865_RREF = 430.0f;  // résistance de référence des modules PT100

// Registre RTD 16 bits (bit 0 = fault). Retourne la résistance (ohm) ou NAN si fault.
float max31865Resistance(std::uint16_t registreRtd, float rRef = MAX31865_RREF);

// Callendar–Van Dusen (IEC 60751), inverse : résistance -> °C, valide -200…+850 °C.
float pt100Temperature(float resistanceOhm);

// --- Transmetteur de pression ratiométrique 0,5-4,5 V ------------------------------
struct TransmetteurPression {
  float pMaxBar;         // pression (relative) à 4,5 V
  float rapportDiviseur;  // V_adc = V_capteur * rapport (ex. 3,3/5 = 0,66)
};

// NAN si V capteur < 0,4 V (fil coupé) ou > 4,6 V (court-circuit).
float pressionDepuisTensionAdc(const TransmetteurPression& t, float vAdc);

// --- Valeur efficace (SCT-013, ZMPT101B) ----------------------------------------------
// RMS des échantillons ADC centrés sur leur moyenne, multipliée par le coefficient d'étalonnage.
// NAN si moins de 2 échantillons.
float valeurEfficace(const std::uint16_t* echantillons, std::size_t n, float coefficient);

}  // namespace ddf

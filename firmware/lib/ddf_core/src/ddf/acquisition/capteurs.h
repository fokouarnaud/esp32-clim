// Conversions capteurs (partie logique des pilotes) — US-A1 CA3/CA4. (Températures : ddf/acquisition/ds18b20.h.)
// Les pilotes `real` lisent les registres / l'ADC ; ces fonctions pures convertissent et valident.
#pragma once

#include <cstddef>
#include <cstdint>

namespace ddf {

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

// --- Tension secteur (ZMPT101B) ----------------------------------------------------------
// Fenêtre admise pour le point milieu (moyenne des codes ADC) d'un signal alternatif centré.
struct FenetreAlternatif {
  std::uint16_t milieuMin;
  std::uint16_t milieuMax;
};

// Valeur efficace de la tension secteur, ou NAN (capteur en défaut, jamais « tension basse ») si :
//  - la moyenne sort de la fenêtre : module débranché, entrée en l'air ou tirée à la masse ;
//  - un échantillon touche 0 ou 4095 : signal écrêté (gain du module mal réglé) ;
//  - la valeur est sous uMinPlausibleV : l'ESP32 est alimenté par ce même secteur (HLK-10M05),
//    il ne peut pas fonctionner sous cette tension ; une telle lecture est un défaut de capteur.
// Ainsi un capteur débranché lève F10 et ne provoque jamais la coupure de sûreté U_MIN.
float tensionSecteur(const std::uint16_t* echantillons, std::size_t n, float coefficient,
                     const FenetreAlternatif& milieu, float uMinPlausibleV);

// --- Courants (SCT-013 sur point milieu) -------------------------------------------------
// Valeur efficace du courant, ou NAN (capteur en défaut) si la moyenne sort de la fenêtre (pince,
// pont ou résistance de charge absents : entrée en l'air ou à la masse) ou si un échantillon touche
// 0 ou 4095 (écrêtage). Pas de seuil bas : 0 A est une vraie mesure (moteur à l'arrêt). US-A1 CA4.
float courantEfficace(const std::uint16_t* echantillons, std::size_t n, float coefficient,
                      const FenetreAlternatif& milieu);

}  // namespace ddf

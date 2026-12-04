// Interfaces matérielles minimales (HAL). Les pilotes ne dépendent que d'elles :
// en `real`, adaptateurs Arduino (SPI, Wire, Serial2, analogRead) ; en test, faux composants.
#pragma once

#include <cstddef>
#include <cstdint>
#include <string>

namespace ddf {

class BusSpi {
 public:
  virtual ~BusSpi() = default;
  // Transaction full-duplex sur la ligne CS `cs` (sélection/désélection incluses).
  virtual void transferer(int cs, const std::uint8_t* tx, std::uint8_t* rx, std::size_t n) = 0;
};

class BusI2c {
 public:
  virtual ~BusI2c() = default;
  virtual bool ecrire(std::uint8_t adresse, const std::uint8_t* donnees, std::size_t n) = 0;
  virtual bool lire(std::uint8_t adresse, std::uint8_t* donnees, std::size_t n) = 0;
};

class LiaisonSerie {
 public:
  virtual ~LiaisonSerie() = default;
  virtual void ecrire(const std::string& texte) = 0;
  virtual int lireOctet() = 0;  // -1 si rien n'est disponible (jamais bloquant)
};

class EntreeAnalogique {
 public:
  virtual ~EntreeAnalogique() = default;
  virtual std::uint16_t lireBrut(int broche) = 0;  // 12 bits
  virtual float lireVolts(int broche) = 0;         // tension étalonnée (V)
  // Tension lue avec le tirage interne vers la masse activé un instant (GPIO32/33 de l'ESP32) :
  // une entrée reliée à un transmetteur bouge à peine, une entrée en l'air tombe à ~0 V.
  // Par défaut (HAL sans ce tirage : simulation) : même valeur que lireVolts.
  virtual float lireVoltsTireBas(int broche) { return lireVolts(broche); }
  // n échantillons bruts espacés de periodeUs (pour les valeurs efficaces 50 Hz).
  virtual void echantillonner(int broche, std::uint16_t* sortie, std::size_t n, unsigned periodeUs) = 0;
};

class BusOneWire {
 public:
  virtual ~BusOneWire() = default;
  virtual bool reinitialiser() = 0;  // impulsion de reset ; true si au moins une sonde répond (présence)
  virtual void ecrireOctet(std::uint8_t octet) = 0;
  virtual std::uint8_t lireOctet() = 0;
};

// Broches tout-ou-rien de l'ESP32 (entrées ILS / opto, sorties buzzer / voyant).
class BrochesNumeriques {
 public:
  virtual ~BrochesNumeriques() = default;
  virtual bool lire(int broche) = 0;  // niveau logique lu
  // Lecture avec le tirage interne imposé (haut ou bas) : une entrée en l'air suit ce tirage,
  // une entrée reliée garde son niveau (test de présence de l'opto de dégivrage).
  virtual bool lireAvecTirage(int broche, bool haut) {
    (void)haut;
    return lire(broche);
  }
  virtual void ecrire(int broche, bool niveau) = 0;
};

class LecteurDht {
 public:
  virtual ~LecteurDht() = default;
  virtual bool lire(float& temperatureC, float& humidite) = 0;  // false : capteur muet
};

}  // namespace ddf

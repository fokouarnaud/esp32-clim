// Adaptateurs Arduino des interfaces ddf/hal/bus.h (env `real` uniquement).
// Volontairement minces : toute la logique est dans ddf_core et testée sur PC.
#pragma once

#include <driver/gpio.h>
#include <Arduino.h>
#include <DHT.h>
#include <OneWire.h>
#include <Preferences.h>
#include <SPI.h>
#include <Wire.h>

#include "ddf/hal/bus.h"
#include "ddf/modele/persistance.h"
#include "ddf/acquisition/source_capteurs.h"

namespace hal {

class SpiArduino : public ddf::BusSpi {
 public:
  void transferer(int cs, const std::uint8_t* tx, std::uint8_t* rx, std::size_t n) override {
    SPI.beginTransaction(SPISettings(4000000, MSBFIRST, SPI_MODE0));  // carte microSD
    digitalWrite(cs, LOW);
    for (std::size_t i = 0; i < n; ++i) rx[i] = SPI.transfer(tx[i]);
    digitalWrite(cs, HIGH);
    SPI.endTransaction();
  }
};

// Bus 1-Wire des DS18B20 (bibliothèque OneWire). Sondes alimentées en 3 fils (pas parasite).
class OneWireArduino : public ddf::BusOneWire {
 public:
  explicit OneWireArduino(uint8_t broche) : ow_(broche) {}
  bool reinitialiser() override { return ow_.reset() == 1; }
  void ecrireOctet(std::uint8_t b) override { ow_.write(b); }
  std::uint8_t lireOctet() override { return ow_.read(); }

  // Découverte : remplit `a` dans l'ordre de recherche ; retourne le nombre de DS18B20 trouvées.
  int chercher(ddf::AffectationSondes& a) {
    int n = 0;
    uint8_t rom[8];
    ow_.reset_search();
    while (n < 5 && ow_.search(rom)) {
      ddf::AdresseOneWire adr;
      for (int i = 0; i < 8; ++i) adr.o[i] = rom[i];
      if (ddf::adresseDs18b20Valide(adr)) a.sondes[n++] = adr;
    }
    return n;
  }

 private:
  OneWire ow_;
};

class I2cArduino : public ddf::BusI2c {
 public:
  bool ecrire(std::uint8_t a, const std::uint8_t* d, std::size_t n) override {
    Wire.beginTransmission(a);
    Wire.write(d, n);
    return Wire.endTransmission() == 0;
  }
  bool lire(std::uint8_t a, std::uint8_t* d, std::size_t n) override {
    if (Wire.requestFrom(static_cast<int>(a), static_cast<int>(n)) != static_cast<int>(n)) return false;
    for (std::size_t i = 0; i < n; ++i) d[i] = static_cast<std::uint8_t>(Wire.read());
    return true;
  }
};

class SerieArduino : public ddf::LiaisonSerie {
 public:
  explicit SerieArduino(HardwareSerial& s) : s_(s) {}
  void ecrire(const std::string& t) override { s_.write(reinterpret_cast<const uint8_t*>(t.data()), t.size()); }
  int lireOctet() override { return s_.available() ? s_.read() : -1; }

 private:
  HardwareSerial& s_;
};

// GPIO tout-ou-rien (ddf/acquisition/tor.h) : buzzer, voyant en sortie ; opto en entrée.
// L'ILS de porte (GPIO39) est lu en tension par AdcArduino (SourceCapteurs).
class BrochesArduino : public ddf::BrochesNumeriques {
 public:
  void configurer(const ddf::BrochageTor& b) {
    pinMode(b.buzzer, OUTPUT);
    digitalWrite(b.buzzer, LOW);
    pinMode(b.voyant, OUTPUT);
    digitalWrite(b.voyant, LOW);
    pinMode(b.degivrage, INPUT_PULLUP);  // en plus du 10 kohm placé côté opto
    buzzer_ = b.buzzer;
  }
  bool lire(int broche) override { return digitalRead(broche) == HIGH; }
  // Test de présence : une entrée en l'air suit le tirage interne (~45 kohm) ; reliée au 10 kohm
  // côté opto ou à l'opto passant, elle garde son niveau.
  bool lireAvecTirage(int broche, bool haut) override {
#ifdef CF_DDF_VELXIO
    // velxio.dev impose le niveau du tirage interne à chaque pinMode et masque l'opto jusqu'au
    // changement suivant du circuit : lecture simple (le test « opto retiré » est couvert par les
    // tests unitaires et la carte réelle).
    (void)haut;
    return lire(broche);
#else
    pinMode(broche, haut ? INPUT_PULLUP : INPUT_PULLDOWN);
    delayMicroseconds(50);
    return digitalRead(broche) == HIGH;
#endif
  }
  void ecrire(int broche, bool niveau) override {
#ifdef CF_DDF_VELXIO
    // velxio.dev traite son buzzer comme un buzzer PASSIF : un front haut démarre le son, mais le
    // retour à l'état bas ne l'arrête pas (seul un PWM à 0 % l'arrête). On le pilote donc par
    // tone()/noTone(). Sur l'armoire (buzzer actif), digitalWrite suffit : code inchangé.
    if (broche == buzzer_) {
      if (niveau != buzzerActif_) niveau ? tone(broche, FREQ_BUZZER_VELXIO_HZ) : noTone(broche);
      buzzerActif_ = niveau;
      return;
    }
#endif
    digitalWrite(broche, niveau ? HIGH : LOW);
  }

 private:
  int buzzer_ = -1;
#ifdef CF_DDF_VELXIO
  static constexpr unsigned FREQ_BUZZER_VELXIO_HZ = 2000;  // son du simulateur seulement
  bool buzzerActif_ = false;
#endif
};

class AdcArduino : public ddf::EntreeAnalogique {
 public:
  std::uint16_t lireBrut(int b) override { return static_cast<std::uint16_t>(analogRead(b)); }
  // Tension étalonnée (eFuse) sur la carte réelle. Sans étalonnage (QEMU/Velxio),
  // analogReadMilliVolts() renvoie 0 : on bascule alors une fois pour toutes sur la
  // conversion linéaire brute 0..4095 -> 0..3,3 V (atténuation 11 dB).
  float lireVolts(int b) override {
    if (mode_ == MODE_INCONNU) {
      const uint32_t mv = analogReadMilliVolts(b);
      const int brut = analogRead(b);
      if (mv == 0 && brut > 0) mode_ = MODE_BRUT;
      else if (mv > 0) mode_ = MODE_ETALONNE;
      else return 0.0f;
    }
    if (mode_ == MODE_BRUT) return analogRead(b) * 3.3f / 4095.0f;
    return analogReadMilliVolts(b) / 1000.0f;
  }
  // Test d'entrée en l'air (transmetteurs de pression) : tirage interne ~45 kohm vers la masse
  // pendant une lecture. Seules GPIO32/33 en ont un parmi les entrées ADC1 (34-39 : non).
  float lireVoltsTireBas(int b) override {
    if (b != 32 && b != 33) return lireVolts(b);
    gpio_pulldown_en(static_cast<gpio_num_t>(b));
    delayMicroseconds(200);
    const float v = lireVolts(b);
    gpio_pulldown_dis(static_cast<gpio_num_t>(b));
    delayMicroseconds(200);  // le pont reprend sa tension avant la mesure
    return v;
  }
  void echantillonner(int b, std::uint16_t* s, std::size_t n, unsigned periodeUs) override {
    uint32_t t = micros();
    for (std::size_t i = 0; i < n; ++i) {
      s[i] = static_cast<std::uint16_t>(analogRead(b));
      t += periodeUs;
      while (static_cast<int32_t>(micros() - t) < 0) {
      }
    }
  }

 private:
  enum { MODE_INCONNU, MODE_ETALONNE, MODE_BRUT };
  int mode_ = MODE_INCONNU;
};

// DHT11 : 1 lecture au plus toutes les 2 s ; entre deux, la dernière valeur est renvoyée.
class DhtArduino : public ddf::LecteurDht {
 public:
  explicit DhtArduino(int broche, uint8_t type = DHT11) : dht_(broche, type) {}
  void begin() { dht_.begin(); }
  bool lire(float& t, float& h) override {
    if (millis() - derniere_ >= 2000 || !valide_) {
      derniere_ = millis();
      const float nt = dht_.readTemperature(), nh = dht_.readHumidity();
      valide_ = !isnan(nt) && !isnan(nh);
      if (valide_) { t_ = nt; h_ = nh; }
    }
    t = t_;
    h = h_;
    return valide_;
  }

 private:
  DHT dht_;
  unsigned long derniere_ = 0;
  bool valide_ = false;
  float t_ = NAN, h_ = NAN;
};

class StockageNvs : public ddf::Stockage {
 public:
  void begin() { p_.begin("cf-ddf", false); }
  bool ecrireFloat(const std::string& c, float v) override {
    return c.size() <= ddf::LONGUEUR_CLE_NVS_MAX && p_.putFloat(c.c_str(), v) == sizeof(float);
  }
  bool lireFloat(const std::string& c, float& v) const override {
    Preferences& p = const_cast<Preferences&>(p_);
    if (!p.isKey(c.c_str())) return false;
    v = p.getFloat(c.c_str(), NAN);
    return true;
  }

 private:
  Preferences p_;
};

}  // namespace hal

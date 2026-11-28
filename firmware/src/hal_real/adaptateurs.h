// Adaptateurs Arduino des interfaces ddf/bus.h (env `real` uniquement).
// Volontairement minces : toute la logique est dans ddf_core et testée sur PC.
#pragma once

#include <Arduino.h>
#include <DHT.h>
#include <Preferences.h>
#include <SPI.h>
#include <Wire.h>

#include "ddf/bus.h"
#include "ddf/persistance.h"

namespace hal {

class SpiArduino : public ddf::BusSpi {
 public:
  void transferer(int cs, const std::uint8_t* tx, std::uint8_t* rx, std::size_t n) override {
    SPI.beginTransaction(SPISettings(1000000, MSBFIRST, SPI_MODE1));  // MAX31865 : mode 1 ou 3
    digitalWrite(cs, LOW);
    for (std::size_t i = 0; i < n; ++i) rx[i] = SPI.transfer(tx[i]);
    digitalWrite(cs, HIGH);
    SPI.endTransaction();
  }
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

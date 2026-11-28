/*
 * max31865.chip.c — MAX31865 (PT100 -> SPI) pour Velxio, projet CF-DDF.
 * Reproduit le faux composant validé par firmware/test/test_max31865 :
 *  - 1er octet après CS bas = adresse (bit 7 = écriture), auto-incrément ;
 *  - registres 0x00 config, 0x01-0x02 RTD (bit 0 = faute), 0x07 faute ;
 *  - écrire le bit 1 de config efface la faute.
 * Réglages : « temperature » (°C, PT100 IEC 60751, Rref 430 ohm) et « sonde_ouverte ».
 */
#include "velxio-chip.h"
#include <math.h>
#include <stdlib.h>

typedef struct {
  vx_pin CS, SCK, MOSI, MISO;
  vx_spi spi;
  vx_attr a_temp, a_ouverte;
  uint8_t reg[8];
  int premier, ecriture;
  uint8_t adr;
  uint8_t buf[1];
} etat_t;

static double resistance(double t) {
  const double A = 3.9083e-3, B = -5.775e-7, C = -4.183e-12;
  double r = 1.0 + A * t + B * t * t;
  if (t < 0) r += C * (t - 100.0) * t * t * t;
  return 100.0 * r;
}

static void maj_rtd(etat_t* s) {
  if (vx_attr_read(s->a_ouverte) >= 0.5) {
    s->reg[1] = 0xFF; s->reg[2] = 0xFF; s->reg[7] = 0x84;  /* haut seuil + entrée ouverte */
    return;
  }
  if (s->reg[7]) { s->reg[2] |= 1; return; }  /* faute non effacée */
  long code = lround(resistance(vx_attr_read(s->a_temp)) / 430.0 * 32768.0);
  if (code > 32767) code = 32767;
  if (code < 0) code = 0;
  uint16_t r = (uint16_t)(code << 1);
  s->reg[1] = (uint8_t)(r >> 8);
  s->reg[2] = (uint8_t)(r & 0xFF);
}

static uint8_t echange(etat_t* s, uint8_t mosi) {
  if (s->premier) {
    s->premier = 0;
    s->ecriture = (mosi & 0x80) != 0;
    s->adr = mosi & 0x7F;
    maj_rtd(s);
    return 0;
  }
  uint8_t a = s->adr++ & 7;
  if (s->ecriture) {
    uint8_t v = mosi;
    if (a == 0 && (v & 0x02)) { s->reg[7] = 0; v &= (uint8_t)~0x02; }
    s->reg[a] = v;
    return 0;
  }
  return s->reg[a];
}

static void armer(etat_t* s) {
  s->buf[0] = s->premier ? 0 : (s->ecriture ? 0 : s->reg[s->adr & 7]);
  vx_spi_start(s->spi, s->buf, 1);
}

static void sur_cs(void* ud, vx_pin pin, int valeur) {
  etat_t* s = (etat_t*)ud;
  (void)pin;
  (void)valeur;
  s->premier = 1;
  armer(s);
}

static uint8_t sur_echange(void* ud, uint8_t mosi) {
  etat_t* s = (etat_t*)ud;
  uint8_t miso = echange(s, mosi);
  armer(s);
  return miso;
}

static void sur_fin(void* ud, uint8_t* buffer, uint32_t n) {
  etat_t* s = (etat_t*)ud;
  if (n == 0) return;
  echange(s, buffer[0]);
  armer(s);
}

void chip_setup(void) {
  etat_t* s = (etat_t*)calloc(1, sizeof(etat_t));
  s->CS = vx_pin_register("CS", VX_INPUT_PULLUP);
  s->SCK = vx_pin_register("SCK", VX_INPUT);
  s->MOSI = vx_pin_register("MOSI", VX_INPUT);
  s->MISO = vx_pin_register("MISO", VX_INPUT);
  vx_pin_register("VIN", VX_INPUT);
  vx_pin_register("GND", VX_INPUT);
  s->a_temp = vx_attr_register("temperature", -18.0);
  s->a_ouverte = vx_attr_register("sonde_ouverte", 0.0);
  s->premier = 1;
  vx_spi_config cfg = {
      .sck = s->SCK, .mosi = s->MOSI, .miso = s->MISO, .cs = s->CS,
      .mode = 1, .on_done = sur_fin, .user_data = s, .on_exchange = sur_echange,
  };
  s->spi = vx_spi_attach(&cfg);
  vx_pin_watch(s->CS, VX_EDGE_BOTH, sur_cs, s);
  armer(s);
  vx_log("MAX31865 PT100 pret");
}

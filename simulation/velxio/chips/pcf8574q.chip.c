/*
 * pcf8574q.chip.c — PCF8574 quasi-bidirectionnel pour Velxio (projet CF-DDF).
 * D'après le composant PCF8574 de la bibliothèque Velxio (MIT), corrigé : un bit à 1
 * devient une entrée avec tirage haut (un interrupteur peut la mettre à la masse),
 * un bit à 0 tire la broche à l'état bas. Démarrage : tout à 1 (comme le vrai composant).
 */
#include "velxio-chip.h"
#include <stdlib.h>

static const char* NOMS[8] = {"P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7"};

typedef struct {
  vx_pin P[8];
  uint8_t verrou;
} etat_t;

static void appliquer(etat_t* s) {
  for (int i = 0; i < 8; i++) {
    if ((s->verrou >> i) & 1) vx_pin_set_mode(s->P[i], VX_INPUT_PULLUP);
    else vx_pin_set_mode(s->P[i], VX_OUTPUT_LOW);
  }
}

static bool sur_connexion(void* ud, uint8_t adr, bool lecture) { (void)ud; (void)adr; (void)lecture; return true; }
static bool sur_ecriture(void* ud, uint8_t octet) { etat_t* s = (etat_t*)ud; s->verrou = octet; appliquer(s); return true; }
static uint8_t sur_lecture(void* ud) {
  etat_t* s = (etat_t*)ud;
  uint8_t v = 0;
  for (int i = 0; i < 8; i++)
    if (vx_pin_read(s->P[i])) v |= (uint8_t)(1 << i);
  return v;
}
static void sur_stop(void* ud) { (void)ud; }

void chip_setup(void) {
  etat_t* s = (etat_t*)calloc(1, sizeof(etat_t));
  for (int i = 0; i < 8; i++) s->P[i] = vx_pin_register(NOMS[i], VX_INPUT_PULLUP);
  vx_pin_register("GND", VX_INPUT);
  vx_pin_register("VCC", VX_INPUT);
  s->verrou = 0xFF;
  appliquer(s);
  vx_i2c_config cfg = {
      .address = 0x20,
      .scl = vx_pin_register("SCL", VX_INPUT),
      .sda = vx_pin_register("SDA", VX_INPUT),
      .on_connect = sur_connexion, .on_read = sur_lecture, .on_write = sur_ecriture,
      .on_stop = sur_stop, .user_data = s,
  };
  vx_i2c_attach(&cfg);
  vx_log("PCF8574 quasi-bidirectionnel pret (0x20)");
}

// Signalisation locale : buzzer, voyant, écran OLED — US-D2 (AGENTS.md, PRD-3).
#pragma once

#include <string>

#include "ddf/diagnostic/diagnostic.h"
#include "ddf/surete/surete.h"

namespace ddf {

enum class Voyant : unsigned char { ETEINT, CLIGNOTANT, FIXE };

struct EtatSignalisation {
  bool buzzer;
  Voyant voyant;  // CLIGNOTANT = suspect, FIXE = confirmé ou coupure de sûreté
};

constexpr long DUREE_SILENCE_BUZZER_S = 30L * 60L;

class SignalisationLocale {
 public:
  EtatSignalisation evaluer(long t, const SortieDiagnostic& diag, const EtatSurete& surete);

  // Silence (acquittement web ou SMS « OK ») : coupe le buzzer 30 min ; un NOUVEAU défaut confirmé
  // ou une NOUVELLE coupure de sûreté le réarme. Le voyant reste allumé tant que l'alarme dure.
  void couperBuzzer(long t);

 private:
  bool silence_ = false;
  long finSilence_ = 0;
  CodeDefaut defautSilencie_ = CodeDefaut::AUCUN;
  CodeDefaut dernier_ = CodeDefaut::AUCUN;
  bool coupe_ = false;  // coupure de sûreté au cycle précédent (détection d'une nouvelle coupure)
};

constexpr std::size_t OLED_COLONNES = 21;  // SSD1306 128x64, police 6x8
constexpr std::size_t OLED_LIGNES = 4;

// 4 lignes de 21 caractères au plus : T enceinte, HP/BP, état, code défaut.
struct TexteOled {
  std::string lignes[OLED_LIGNES];
};

TexteOled formaterOled(const Mesure& tAmb, const Mesure& pHp, const Mesure& pBp,
                       const SortieDiagnostic& diag, const EtatSurete& surete);

}  // namespace ddf

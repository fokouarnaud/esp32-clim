// Grandeurs de diagnostic et référence saine — US-B1 (AGENTS.md, PRD-3/PRD-4).
#pragma once

#include <cstddef>

#include "ddf/modele/modele.h"
#include "ddf/modele/thermo.h"

namespace ddf {

// Grandeurs observées par la matrice symptômes -> défauts.
enum class Grandeur : unsigned char {
  BP,      // tsatEvap (°C)
  HP,      // tsatCond (°C)
  SH,      // surchauffe (K)
  SC,      // sous-refroidissement (K)
  APP_CD,  // approche condenseur (K)
  DT_REF,  // écart refoulement / Tsat cond (K)
  I_CMP,   // courant compresseur normalisé (-)
  I_VEV,   // courant ventilateur évaporateur (A)
  T_AMB,   // température enceinte (°C)
  U_SEC,   // tension secteur (V)
  NB
};

constexpr std::size_t NB_GRANDEURS = static_cast<std::size_t>(Grandeur::NB);

struct VecteurGrandeurs {
  Mesure v[NB_GRANDEURS];
  const Mesure& operator[](Grandeur g) const { return v[static_cast<std::size_t>(g)]; }
  Mesure& operator[](Grandeur g) { return v[static_cast<std::size_t>(g)]; }
};

VecteurGrandeurs extraireGrandeurs(const Echantillon& e, const GrandeursDerivees& d);

struct StatGrandeur {
  float moyenne;
  float ecartType;
  unsigned long n;
};

// Entité ReferenceSaine (PRD-4).
struct ReferenceSaine {
  StatGrandeur g[NB_GRANDEURS];
  bool estParDefaut;  // true = seuils de littérature (US-B1 CA3)
  long debut;
  long fin;
  const StatGrandeur& operator[](Grandeur x) const { return g[static_cast<std::size_t>(x)]; }
};

// Référence de littérature : enceinte négative R404A à capillaire.
ReferenceSaine referenceParDefaut();

enum class ResultatApprentissage : unsigned char {
  ACCEPTE,
  REFUSE_DEFAUT_ACTIF,
  REFUSE_DONNEES_INVALIDES,  // < 80 % d'échantillons valides sur une grandeur
  REFUSE_DUREE_INSUFFISANTE,
};

class ApprentissageReference {
 public:
  explicit ApprentissageReference(long dureeMinS = 24L * 3600L);

  // regimeStable : compresseur ON stabilisé, hors dégivrage / porte / démarrage.
  void ajouter(long ts, const VecteurGrandeurs& x, bool regimeStable, bool defautActif);

  // En cas de refus, `sortie` n'est pas modifiée.
  ResultatApprentissage terminer(ReferenceSaine& sortie) const;

 private:
  long dureeMinS_;
  bool vide_;
  long debut_;
  long fin_;
  bool defautVu_;
  unsigned long nStables_;
  unsigned long nValides_[NB_GRANDEURS];
  double moyenne_[NB_GRANDEURS];  // Welford
  double m2_[NB_GRANDEURS];
};

}  // namespace ddf

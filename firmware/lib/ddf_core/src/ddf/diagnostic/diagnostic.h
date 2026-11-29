// Moteur de diagnostic procédural — US-B2 CA3/CA4, US-B3 (AGENTS.md, PRD-3).
#pragma once

#include "ddf/diagnostic/matrice.h"
#include "ddf/modele/modele.h"
#include "ddf/diagnostic/reference.h"

namespace ddf {

struct ParametresDiagnostic {
  float kSigma = 3.0f;
  float seuilScore = 0.85f;
  int persistanceCycles = 30;          // ~5 min à 10 s par cycle
  long inhibitionDemarrageS = 300;     // 5 min après démarrage compresseur
  long egouttageS = 600;               // après la fin du dégivrage
  long porteMaxS = 300;                // porte ouverte au-delà -> F8 direct
};

enum class EtatDiagnostic : unsigned char { AUCUN, INHIBE, SUSPECT, CONFIRME };

const char* texteEtatDiagnostic(EtatDiagnostic e);  // "AUCUN", "INHIBE"… (console, OLED)

struct SortieDiagnostic {
  EtatDiagnostic etat;
  CodeDefaut defaut;    // candidat (SUSPECT) ou défaut confirmé (CONFIRME / INHIBE)
  float score;
  CodeVoie voieEnDefaut;  // significatif seulement pour F10
};

class MoteurDiagnostic {
 public:
  explicit MoteurDiagnostic(const ParametresDiagnostic& p = ParametresDiagnostic());

  void definirReference(const ReferenceSaine& ref);

  // Un appel par cycle. `e` fournit la validité des voies, PORTE et DEGIV ;
  // `x` les grandeurs de diagnostic ; `compresseurOn` l'état de marche.
  SortieDiagnostic evaluer(const Echantillon& e, const VecteurGrandeurs& x, bool compresseurOn);

 private:
  SortieDiagnostic suivre(CodeDefaut candidat, float score, CodeVoie voie);

  ParametresDiagnostic p_;
  ReferenceSaine ref_;
  CodeDefaut candidat_;
  int persistance_;
  CodeDefaut confirme_;
  int absence_;
  bool compresseurOnPrec_;
  long debutMarche_;
  bool degivragePrec_;
  long finDegivrage_;
  bool degivrageVu_;
  bool portePrec_;
  long ouverturePorte_;
};

}  // namespace ddf

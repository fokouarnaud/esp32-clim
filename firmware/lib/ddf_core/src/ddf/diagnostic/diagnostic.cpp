#include "ddf/diagnostic/diagnostic.h"

namespace ddf {

namespace {

// Voies dont l'invalidité rend le diagnostic non fiable (US-B3). HR_LOC est
// informative ; PORTE et DEGIV sont des entrées TOR.
const CodeVoie kVoiesDiagnostic[] = {
    CodeVoie::T_REF, CodeVoie::T_LIQ, CodeVoie::T_EVI, CodeVoie::T_ASP,
    CodeVoie::T_AMB, CodeVoie::T_ACO, CodeVoie::P_HP,  CodeVoie::P_BP,
    CodeVoie::I_CMP, CodeVoie::I_VEV, CodeVoie::U_SEC, CodeVoie::PORTE, CodeVoie::DEGIV,
};

bool entreeActive(const Mesure& m) { return m.estValide() && m.valeur >= 0.5f; }

}  // namespace

MoteurDiagnostic::MoteurDiagnostic(const ParametresDiagnostic& p)
    : p_(p), ref_(referenceParDefaut()), candidat_(CodeDefaut::AUCUN), persistance_(0),
      confirme_(CodeDefaut::AUCUN), absence_(0), compresseurOnPrec_(false), debutMarche_(0),
      degivragePrec_(false), finDegivrage_(0), degivrageVu_(false), portePrec_(false),
      ouverturePorte_(0) {}

void MoteurDiagnostic::definirReference(const ReferenceSaine& ref) { ref_ = ref; }

SortieDiagnostic MoteurDiagnostic::evaluer(const Echantillon& e, const VecteurGrandeurs& x,
                                           bool compresseurOn) {
  const long t = e.ts;

  // Suivi des transitions (démarrage, fin de dégivrage, ouverture de porte).
  if (compresseurOn && !compresseurOnPrec_) debutMarche_ = t;
  compresseurOnPrec_ = compresseurOn;
  const bool degivrage = entreeActive(e.m(CodeVoie::DEGIV));
  if (!degivrage && degivragePrec_) {
    finDegivrage_ = t;
    degivrageVu_ = true;
  }
  degivragePrec_ = degivrage;
  const bool porte = entreeActive(e.m(CodeVoie::PORTE));
  if (porte && !portePrec_) ouverturePorte_ = t;
  portePrec_ = porte;

  // 1. F10 prioritaire, jamais inhibé.
  for (CodeVoie v : kVoiesDiagnostic)
    if (!e.m(v).estValide()) return suivre(CodeDefaut::F10, 1.0f, v);

  // 2. Porte ouverte trop longtemps -> F8 direct.
  if (porte && t - ouverturePorte_ > p_.porteMaxS) return suivre(CodeDefaut::F8, 1.0f, CodeVoie::PORTE);

  // 3. Inhibitions : le dernier défaut confirmé est conservé, compteurs gelés.
  const bool inhibe = porte || degivrage ||
                      (degivrageVu_ && t - finDegivrage_ < p_.egouttageS) || !compresseurOn ||
                      t - debutMarche_ < p_.inhibitionDemarrageS;
  if (inhibe) return SortieDiagnostic{EtatDiagnostic::INHIBE, confirme_, 0.0f, CodeVoie::T_REF};

  // 4. Matrice symptômes -> défauts.
  const ResultatMatrice r = evaluerMatrice(coderSymptomes(x, ref_, p_.kSigma), p_.seuilScore);
  return suivre(r.defaut, r.score, CodeVoie::T_REF);
}

SortieDiagnostic MoteurDiagnostic::suivre(CodeDefaut candidat, float score, CodeVoie voie) {
  if (candidat == CodeDefaut::AUCUN) {
    candidat_ = CodeDefaut::AUCUN;
    persistance_ = 0;
    if (confirme_ == CodeDefaut::AUCUN) return SortieDiagnostic{EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, score, voie};
    if (++absence_ >= p_.persistanceCycles) {
      confirme_ = CodeDefaut::AUCUN;
      absence_ = 0;
      return SortieDiagnostic{EtatDiagnostic::AUCUN, CodeDefaut::AUCUN, score, voie};
    }
    return SortieDiagnostic{EtatDiagnostic::CONFIRME, confirme_, score, voie};
  }
  absence_ = 0;
  if (candidat == candidat_) {
    ++persistance_;
  } else {
    candidat_ = candidat;
    persistance_ = 1;
  }
  if (persistance_ >= p_.persistanceCycles) {
    confirme_ = candidat;
    return SortieDiagnostic{EtatDiagnostic::CONFIRME, candidat, score, voie};
  }
  return SortieDiagnostic{EtatDiagnostic::SUSPECT, candidat, score, voie};
}

const char* texteEtatDiagnostic(EtatDiagnostic e) {
  switch (e) {
    case EtatDiagnostic::INHIBE: return "INHIBE";
    case EtatDiagnostic::SUSPECT: return "SUSPECT";
    case EtatDiagnostic::CONFIRME: return "CONFIRME";
    case EtatDiagnostic::AUCUN: break;
  }
  return "AUCUN";
}

}  // namespace ddf

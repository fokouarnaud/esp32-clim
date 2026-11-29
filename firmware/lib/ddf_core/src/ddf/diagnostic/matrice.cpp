#include "ddf/diagnostic/matrice.h"

#include <cmath>

namespace ddf {

namespace {

constexpr Tendance B = Tendance::BAISSE;
constexpr Tendance N = Tendance::NORMAL;
constexpr Tendance H = Tendance::HAUSSE;
constexpr Tendance X = Tendance::INDIFFERENT;

// Matrice symptômes -> défauts, enceinte négative R404A à capillaire.
// Colonnes : BP HP SH SC APP_CD DT_REF I_CMP I_VEV T_AMB U_SEC
const Tendance kMatrice[NB_DEFAUTS][NB_GRANDEURS] = {
    /* F1 manque fluide    */ {B, B, H, B, B, H, B, N, H, N},
    /* F2 surcharge        */ {H, H, B, H, H, B, H, N, X, N},
    /* F3 condensation     */ {H, H, X, X, H, H, H, N, H, N},
    /* F4 évap givré       */ {B, B, B, X, X, B, B, N, H, N},
    /* F5 ventilo évap HS  */ {B, B, B, X, X, B, B, B, H, N},
    /* F6 capillaire       */ {B, X, H, H, X, H, B, N, H, N},
    /* F7 compresseur      */ {H, B, X, B, B, H, B, N, H, N},
    /* F8 porte/isolation  */ {H, X, H, X, X, X, X, N, H, N},
    /* F9 sous-tension     */ {X, X, X, X, X, X, H, X, X, B},
    /* F10 capteur         */ {X, X, X, X, X, X, X, X, X, X},
};

const float kPlanchers[NB_GRANDEURS] = {
    1.0f,   // BP (K)
    1.0f,   // HP (K)
    1.0f,   // SH (K)
    1.0f,   // SC (K)
    1.0f,   // APP_CD (K)
    2.0f,   // DT_REF (K)
    0.05f,  // I_CMP normalisé
    0.05f,  // I_VEV (A)
    1.0f,   // T_AMB (K)
    5.0f,   // U_SEC (V)
};

int nbAttendus(CodeDefaut d) {
  int n = 0;
  for (std::size_t g = 0; g < NB_GRANDEURS; ++g)
    if (tendanceAttendue(d, static_cast<Grandeur>(g)) != X) ++n;
  return n;
}

bool aucuneAnomalie(const VecteurSymptomes& s) {
  for (Tendance t : s.t)
    if (t == B || t == H) return false;
  return true;
}

}  // namespace

float plancherGrandeur(Grandeur g) {
  const std::size_t i = static_cast<std::size_t>(g);
  return i < NB_GRANDEURS ? kPlanchers[i] : 1.0f;
}

Tendance coderSymptome(const Mesure& x, const StatGrandeur& ref, float kSigma, float plancher) {
  if (!x.estValide()) return X;
  const float seuil = std::fmax(kSigma * ref.ecartType, plancher);
  const float ecart = x.valeur - ref.moyenne;
  if (ecart > seuil) return H;
  if (ecart < -seuil) return B;
  return N;
}

VecteurSymptomes coderSymptomes(const VecteurGrandeurs& x, const ReferenceSaine& ref, float kSigma) {
  VecteurSymptomes s;
  for (std::size_t i = 0; i < NB_GRANDEURS; ++i)
    s.t[i] = coderSymptome(x.v[i], ref.g[i], kSigma, kPlanchers[i]);
  return s;
}

Tendance tendanceAttendue(CodeDefaut d, Grandeur g) {
  const int i = static_cast<int>(d);
  const std::size_t j = static_cast<std::size_t>(g);
  if (i < 1 || i > static_cast<int>(NB_DEFAUTS) || j >= NB_GRANDEURS) return X;
  return kMatrice[i - 1][j];
}

float scoreDefaut(CodeDefaut d, const VecteurSymptomes& s) {
  int attendus = 0;
  int observes = 0;
  for (std::size_t g = 0; g < NB_GRANDEURS; ++g) {
    const Tendance t = tendanceAttendue(d, static_cast<Grandeur>(g));
    if (t == X) continue;
    ++attendus;
    if (s.t[g] == t) ++observes;
  }
  return attendus == 0 ? 0.0f : static_cast<float>(observes) / static_cast<float>(attendus);
}

ResultatMatrice evaluerMatrice(const VecteurSymptomes& s, float seuilScore) {
  ResultatMatrice meilleur{CodeDefaut::AUCUN, 0.0f};
  if (aucuneAnomalie(s)) return meilleur;
  int specificite = 0;
  for (int i = 1; i <= static_cast<int>(NB_DEFAUTS); ++i) {
    const CodeDefaut d = static_cast<CodeDefaut>(i);
    const float sc = scoreDefaut(d, s);
    const int n = nbAttendus(d);
    if (sc > meilleur.score || (sc == meilleur.score && n > specificite)) {
      meilleur = {d, sc};
      specificite = n;
    }
  }
  if (meilleur.score < seuilScore) return ResultatMatrice{CodeDefaut::AUCUN, meilleur.score};
  return meilleur;
}

}  // namespace ddf

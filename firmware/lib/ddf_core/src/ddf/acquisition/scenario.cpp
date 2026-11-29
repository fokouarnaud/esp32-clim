#include "ddf/acquisition/scenario.h"

#include <cmath>

#include "ddf/modele/thermo.h"

namespace ddf {

namespace {

// Point de fonctionnement sain : enceinte négative R404A, condenseur à air (local ~30 °C).
struct PointFonctionnement {
  float bp;    // Tsat évaporation, °C
  float hp;    // Tsat condensation, °C
  float sh;    // surchauffe, K
  float sc;    // sous-refroidissement, K
  float dt;    // T refoulement - Tsat cond, K
  float iRel;  // courant compresseur / nominal
  float iVev;  // courant ventilateur évaporateur, A
  float tAmb;  // température enceinte, °C
  float u;     // tension secteur, V
};

const PointFonctionnement SAIN = {-30.0f, 42.0f, 8.0f, 4.0f, 45.0f, 1.0f, 0.3f, -18.0f, 220.0f};
constexpr float T_AIR_CONDENSEUR = 30.0f;
constexpr float HR_LOCAL = 60.0f;

// Écarts au point sain, défaut pleinement installé. Signes cohérents avec la matrice
// symptômes ; l'approche condenseur suit HP car l'air du local ne change pas.
//                                         BP     HP    SH    SC    DT     I      IVEV    TAMB  U
const PointFonctionnement ECARTS[11] = {
    /* NORMAL                       */ {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f},
    /* F1 manque de fluide          */ {-6.0f, -6.0f, 8.0f, -3.0f, 15.0f, -0.2f, 0.0f, 6.0f, 0.0f},
    /* F2 surcharge                 */ {4.0f, 6.0f, -4.0f, 4.0f, -10.0f, 0.25f, 0.0f, 0.0f, 0.0f},
    /* F3 mauvaise condensation     */ {4.0f, 10.0f, 0.0f, 0.0f, 15.0f, 0.3f, 0.0f, 5.0f, 0.0f},
    /* F4 évaporateur givré         */ {-6.0f, -4.0f, -4.0f, 0.0f, -10.0f, -0.2f, 0.0f, 6.0f, 0.0f},
    /* F5 ventilateur évap HS       */ {-6.0f, -4.0f, -4.0f, 0.0f, -10.0f, -0.2f, -0.28f, 6.0f, 0.0f},
    /* F6 capillaire obstrué        */ {-8.0f, 0.0f, 10.0f, 5.0f, 15.0f, -0.25f, 0.0f, 6.0f, 0.0f},
    /* F7 compresseur inefficace    */ {4.0f, -6.0f, 0.0f, -3.0f, 15.0f, -0.3f, 0.0f, 6.0f, 0.0f},
    /* F8 joint de porte abîmé      */ {4.0f, 0.0f, 5.0f, 0.0f, 0.0f, 0.0f, 0.0f, 6.0f, 0.0f},
    /* F9 sous-tension              */ {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.3f, 0.0f, 0.0f, -45.0f},
    /* F10 sonde BP débranchée      */ {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f},
};

const char* const DESCRIPTIONS[11] = {
    "NORMAL : fonctionnement sain, -18 C en enceinte",
    "F1 : fuite lente, perte progressive de charge",
    "F2 : surcharge en fluide apres un appoint excessif",
    "F3 : condenseur encrasse, condensation degradee",
    "F4 : evaporateur pris en glace (degivrage inefficace)",
    "F5 : moteur du ventilateur evaporateur a l'arret",
    "F6 : capillaire partiellement obstrue (bouchon d'humidite)",
    "F7 : clapets du compresseur uses, debit reduit",
    "F8 : joint de porte abime, entrees d'air chaud",
    "F9 : tension secteur basse (175 V)",
    "F10 : transmetteur BP debranche",
};

std::size_t indice(CodeDefaut d) {
  const std::size_t i = static_cast<std::size_t>(d);
  return i <= 10 ? i : 0;
}

}  // namespace

const char* descriptionScenario(CodeDefaut scenario) { return DESCRIPTIONS[indice(scenario)]; }

GenerateurScenario::GenerateurScenario(CodeDefaut scenario, unsigned graine,
                                       const ParametresScenario& p)
    : scenario_(scenario), graine_(graine), p_(p) {}

// Bruit uniforme dans [-amplitude, +amplitude], fonction pure de (graine, t, voie).
float GenerateurScenario::bruit(long t, unsigned voie, float amplitude) const {
  unsigned h = graine_ * 2654435761u ^ static_cast<unsigned>(t) * 2246822519u ^ voie * 3266489917u;
  h ^= h >> 15;
  h *= 2246822519u;
  h ^= h >> 13;
  h *= 3266489917u;
  h ^= h >> 16;
  const float u = static_cast<float>(h & 0xFFFFFFu) / static_cast<float>(0x1000000);
  return (2.0f * u - 1.0f) * amplitude;
}

Echantillon GenerateurScenario::echantillon(long t) const {
  float f = 0.0f;  // avancement du défaut, 0 -> 1
  if (t >= p_.debutDefautS)
    f = p_.rampeS > 0 ? std::fmin(1.0f, static_cast<float>(t - p_.debutDefautS) / p_.rampeS) : 1.0f;
  const PointFonctionnement& d = ECARTS[indice(scenario_)];
  const float bp = SAIN.bp + f * d.bp;
  const float hp = SAIN.hp + f * d.hp;
  const float sh = SAIN.sh + f * d.sh;
  const float sc = SAIN.sc + f * d.sc;
  const float dt = SAIN.dt + f * d.dt;

  auto ok = [](float v) { return Mesure{v, Qualite::OK}; };
  Echantillon e{};
  e.ts = t;
  const float pBp = psatRoseeR404A(bp);
  const float pHp = psatBulleR404A(hp);
  e.m(CodeVoie::P_BP) = ok(pBp * (1.0f + bruit(t, 7, 0.005f)));
  e.m(CodeVoie::P_HP) = ok(pHp * (1.0f + bruit(t, 8, 0.005f)));
  e.m(CodeVoie::T_ASP) = ok(bp + sh + bruit(t, 3, 0.3f));
  e.m(CodeVoie::T_EVI) = ok(bp + 1.0f + bruit(t, 2, 0.3f));
  e.m(CodeVoie::T_LIQ) = ok(hp - sc + bruit(t, 1, 0.3f));
  e.m(CodeVoie::T_REF) = ok(hp + dt + bruit(t, 0, 0.3f));
  e.m(CodeVoie::T_ACO) = ok(T_AIR_CONDENSEUR + bruit(t, 5, 0.3f));
  e.m(CodeVoie::HR_LOC) = ok(HR_LOCAL + bruit(t, 6, 2.0f));
  e.m(CodeVoie::T_AMB) = ok(SAIN.tAmb + f * d.tAmb + bruit(t, 4, 0.3f));
  e.m(CodeVoie::I_CMP) =
      ok(p_.courantNominalA * (SAIN.iRel + f * d.iRel) + bruit(t, 9, 0.02f));
  e.m(CodeVoie::I_VEV) = ok(SAIN.iVev + f * d.iVev + bruit(t, 10, 0.005f));
  e.m(CodeVoie::U_SEC) = ok(SAIN.u + f * d.u + bruit(t, 11, 2.0f));
  e.m(CodeVoie::PORTE) = ok(0.0f);
  e.m(CodeVoie::DEGIV) = ok(0.0f);
  if (scenario_ == CodeDefaut::F10 && t >= p_.debutDefautS) e.m(CodeVoie::P_BP) = mesureInvalide();
  return e;
}

}  // namespace ddf

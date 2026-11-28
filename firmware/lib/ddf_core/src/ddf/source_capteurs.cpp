#include "ddf/source_capteurs.h"

#include <cmath>
#include <vector>

namespace ddf {

namespace {
const CodeVoie VOIES_PT100[5] = {CodeVoie::T_REF, CodeVoie::T_LIQ, CodeVoie::T_EVI, CodeVoie::T_ASP,
                                 CodeVoie::T_AMB};
}  // namespace

SourceCapteurs::SourceCapteurs(BusSpi& spi, LecteurDht& dht, EntreeAnalogique& adc, Pcf8574Es& pcf,
                               const BrochageReel& b, const ConfigCapteurs& c)
    : spi_(spi), dht_(dht), adc_(adc), pcf_(pcf), b_(b), c_(c) {
  for (std::size_t i = 0; i < NB_VOIES; ++i) voies_[i] = voieParDefaut(static_cast<CodeVoie>(i));
}

bool SourceCapteurs::initialiser() {
  bool tous = true;
  for (int cs : b_.csPt100) {
    Max31865 m(spi_, cs);
    if (!m.initialiser()) tous = false;
  }
  return tous;
}

void SourceCapteurs::definirVoies(const Voie voies[NB_VOIES]) {
  for (std::size_t i = 0; i < NB_VOIES; ++i) voies_[i] = voies[i];
}

Mesure SourceCapteurs::efficace(int broche, float coefficient) {
  std::vector<std::uint16_t> s(c_.nEchantillonsRms);
  adc_.echantillonner(broche, s.data(), s.size(), c_.periodeEchantillonUs);
  const float v = valeurEfficace(s.data(), s.size(), coefficient);
  return std::isfinite(v) ? Mesure{v, Qualite::OK} : mesureInvalide();
}

Echantillon SourceCapteurs::lire(long t) {
  Echantillon e{};
  e.ts = t;
  auto voie = [this](CodeVoie c) -> const Voie& { return voies_[static_cast<std::size_t>(c)]; };
  auto poser = [&](CodeVoie c, float brute, bool faute) { e.m(c) = appliquerVoie(voie(c), brute, faute); };

  for (int i = 0; i < 5; ++i) {
    Max31865 m(spi_, b_.csPt100[i]);
    const LectureRtd l = m.lire();
    poser(VOIES_PT100[i], l.temperature.valeur, !l.temperature.estValide());
  }

  float tc = NAN, hr = NAN;
  const bool dhtOk = dht_.lire(tc, hr);
  poser(CodeVoie::T_ACO, tc, !dhtOk);
  poser(CodeVoie::HR_LOC, hr, !dhtOk);

  poser(CodeVoie::P_HP, pressionDepuisTensionAdc(c_.hp, adc_.lireVolts(b_.adcHp)), false);
  poser(CodeVoie::P_BP, pressionDepuisTensionAdc(c_.bp, adc_.lireVolts(b_.adcBp)), false);

  const Mesure iCmp = efficace(b_.adcICmp, c_.coefICmp);
  const Mesure iVev = efficace(b_.adcIVev, c_.coefIVev);
  const Mesure uSec = efficace(b_.adcUSec, c_.coefUSec);
  poser(CodeVoie::I_CMP, iCmp.valeur, !iCmp.estValide());
  poser(CodeVoie::I_VEV, iVev.valeur, !iVev.estValide());
  poser(CodeVoie::U_SEC, uSec.valeur, !uSec.estValide());

  EntreesTor tor{};
  const bool torOk = pcf_.lireEntrees(tor);
  poser(CodeVoie::PORTE, tor.porteOuverte ? 1.0f : 0.0f, !torOk);
  poser(CodeVoie::DEGIV, tor.degivrage ? 1.0f : 0.0f, !torOk);
  return e;
}

}  // namespace ddf

#include "ddf/source_capteurs.h"

#include <cmath>
#include <vector>

namespace ddf {

namespace {
const CodeVoie VOIES_SONDES[5] = {CodeVoie::T_REF, CodeVoie::T_LIQ, CodeVoie::T_EVI, CodeVoie::T_ASP,
                                 CodeVoie::T_AMB};
}  // namespace

SourceCapteurs::SourceCapteurs(BusOneWire& oneWire, LecteurDht& dht, EntreeAnalogique& adc,
                               EsTor& tor, const AffectationSondes& sondes, const BrochageReel& b,
                               const ConfigCapteurs& c)
    : sondes_(oneWire), affectation_(sondes), dht_(dht), adc_(adc), tor_(tor), b_(b), c_(c) {
  for (std::size_t i = 0; i < NB_VOIES; ++i) voies_[i] = voieParDefaut(static_cast<CodeVoie>(i));
}

bool SourceCapteurs::initialiser() {
  bool adressesOk = true;
  for (const AdresseOneWire& a : affectation_.sondes)
    if (!adresseDs18b20Valide(a)) adressesOk = false;
  return sondes_.lancerConversion() && adressesOk;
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
    const Mesure m = sondes_.lire(affectation_.sondes[i]);
    poser(VOIES_SONDES[i], m.valeur, !m.estValide());
  }
  sondes_.lancerConversion();  // lue au cycle suivant (750 ms en 12 bits)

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

  // GPIO directes : toujours lisibles ; un fil d'ILS coupé se lit « porte ouverte » (tirage haut).
  const EntreesTor tor = tor_.lireEntrees();
  poser(CodeVoie::PORTE, tor.porteOuverte ? 1.0f : 0.0f, false);
  poser(CodeVoie::DEGIV, tor.degivrage ? 1.0f : 0.0f, false);
  return e;
}

}  // namespace ddf

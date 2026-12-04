#include "ddf/acquisition/source_capteurs.h"

#include <algorithm>
#include <cmath>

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

Mesure SourceCapteurs::efficace(int broche, float coefficient, const FenetreAlternatif& milieu) {
  std::vector<std::uint16_t> s(c_.nEchantillonsRms);
  adc_.echantillonner(broche, s.data(), s.size(), c_.periodeEchantillonUs);
  const float v = courantEfficace(s.data(), s.size(), coefficient, milieu);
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

  // Test d'entrée en l'air d'abord (tirage interne), puis mesure sans tirage (pont non perturbé).
  auto pression = [this](const TransmetteurPression& t, int broche) -> float {
    if (!(adc_.lireVoltsTireBas(broche) >= c_.vEntreeEnLAirMax)) return NAN;
    return pressionDepuisTensionAdc(t, adc_.lireVolts(broche));
  };
  poser(CodeVoie::P_HP, pression(c_.hp, b_.adcHp), false);
  poser(CodeVoie::P_BP, pression(c_.bp, b_.adcBp), false);

  const Mesure iCmp = efficace(b_.adcICmp, c_.coefICmp, c_.milieuICmp);
  const Mesure iVev = efficace(b_.adcIVev, c_.coefIVev, c_.milieuIVev);
  const Mesure uSec = tension(b_.adcUSec);
  poser(CodeVoie::I_CMP, iCmp.valeur, !iCmp.estValide());
  poser(CodeVoie::I_VEV, iVev.valeur, !iVev.estValide());
  poser(CodeVoie::U_SEC, uSec.valeur, !uSec.estValide());

  // Porte : 3 niveaux de tension ; câble absent = invalide (F10), jamais « fermée » silencieuse.
  const float vPorte = adc_.lireVolts(b_.adcPorte);
  poser(CodeVoie::PORTE, vPorte >= c_.vPorteOuverteMin ? 1.0f : 0.0f, !(vPorte >= c_.vPorteAbsenteMax));

  // Dégivrage : opto absent, ou aucun dégivrage depuis `degivrageMaxAbsentS` -> invalide (F10).
  const EntreesTor tor = tor_.lireEntrees();
  if (premiereLecture_ || tor.degivrage) dernierDegivrage_ = t;
  premiereLecture_ = false;
  const bool degivMuet = t - dernierDegivrage_ > c_.degivrageMaxAbsentS;
  poser(CodeVoie::DEGIV, tor.degivrage ? 1.0f : 0.0f, !tor.degivrageBranche || degivMuet);
  return e;
}

Mesure SourceCapteurs::tension(int broche) {
  std::vector<std::uint16_t> s(c_.nEchantillonsRms);
  adc_.echantillonner(broche, s.data(), s.size(), c_.periodeEchantillonUs);
  const float v = tensionSecteur(s.data(), s.size(), c_.coefUSec, c_.milieuUSec, c_.uPlausibleMinV);
  return std::isfinite(v) ? Mesure{v, Qualite::OK} : mesureInvalide();
}

bool affecterParTemperature(const AdresseOneWire trouvees[5], const float temperatures[5], int n,
                            const float attendues[5], AffectationSondes& a) {
  if (n != 5) return false;
  for (int i = 0; i < 5; ++i)
    if (!std::isfinite(temperatures[i])) return false;
  int ordre[5] = {0, 1, 2, 3, 4};  // ordre[voie] = indice de la sonde découverte
  int meilleur[5] = {0, 1, 2, 3, 4};
  float ecartMin = INFINITY;
  do {  // 5! = 120 rangements : recherche exhaustive
    float ecart = 0.0f;
    for (int v = 0; v < 5; ++v) ecart += std::fabs(temperatures[ordre[v]] - attendues[v]);
    if (ecart < ecartMin) {
      ecartMin = ecart;
      std::copy(ordre, ordre + 5, meilleur);
    }
  } while (std::next_permutation(ordre, ordre + 5));
  for (int v = 0; v < 5; ++v) a.sondes[v] = trouvees[meilleur[v]];
  return true;
}

}  // namespace ddf

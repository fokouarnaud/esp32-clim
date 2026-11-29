#include "ddf/modele/modele.h"

#include "ddf/modele/thermo.h"

#include <cmath>
#include <cstring>

namespace ddf {

namespace {

const char* const kCodesVoies[NB_VOIES] = {
    "T_REF", "T_LIQ", "T_EVI", "T_ASP", "T_AMB", "T_ACO", "HR_LOC",
    "P_HP",  "P_BP",  "I_CMP", "I_VEV", "U_SEC", "PORTE", "DEGIV"};

// Plages physiques admissibles (au-delà = capteur ou câblage douteux).
const Voie kVoies[NB_VOIES] = {
    {CodeVoie::T_REF, "degC", -50.0f, 150.0f, 0.0f, 1.0f},
    {CodeVoie::T_LIQ, "degC", -50.0f, 80.0f, 0.0f, 1.0f},
    {CodeVoie::T_EVI, "degC", -60.0f, 30.0f, 0.0f, 1.0f},
    {CodeVoie::T_ASP, "degC", -60.0f, 40.0f, 0.0f, 1.0f},
    {CodeVoie::T_AMB, "degC", -50.0f, 40.0f, 0.0f, 1.0f},
    {CodeVoie::T_ACO, "degC", 0.0f, 50.0f, 0.0f, 1.0f},  // limite DHT11
    {CodeVoie::HR_LOC, "%", 0.0f, 100.0f, 0.0f, 1.0f},
    {CodeVoie::P_HP, "bar", -1.0f, 35.0f, 0.0f, 1.0f},
    {CodeVoie::P_BP, "bar", -1.0f, 15.0f, 0.0f, 1.0f},
    {CodeVoie::I_CMP, "A", 0.0f, 30.0f, 0.0f, 1.0f},
    {CodeVoie::I_VEV, "A", 0.0f, 5.0f, 0.0f, 1.0f},
    {CodeVoie::U_SEC, "V", 0.0f, 300.0f, 0.0f, 1.0f},
    {CodeVoie::PORTE, "-", 0.0f, 1.0f, 0.0f, 1.0f},
    {CodeVoie::DEGIV, "-", 0.0f, 1.0f, 0.0f, 1.0f},
};

const Defaut kCatalogue[NB_DEFAUTS] = {
    {CodeDefaut::F1, "F1", "Manque de fluide / fuite", Gravite::ALERTE, false,
     "Fuite sur raccord, brasure, vanne Schrader ou echangeur ; charge initiale insuffisante.",
     "Froid insuffisant, remontee de temperature des produits, surchauffe et usure du compresseur, perte de marchandise.",
     "Rechercher la fuite (detecteur, eau savonneuse), reparer, tirer au vide, recharger en R404A a la masse."},
    {CodeDefaut::F2, "F2", "Surcharge de fluide", Gravite::ALERTE, false,
     "Charge excessive lors d'un appoint.",
     "HP elevee, surconsommation, risque de coups de liquide au compresseur.",
     "Recuperer l'excedent de fluide et ajuster la charge a la masse constructeur."},
    {CodeDefaut::F3, "F3", "Mauvaise condensation", Gravite::ALERTE, false,
     "Condenseur encrasse (manque d'entretien), ventilateur condenseur HS, air chaud recycle, local trop chaud.",
     "HP et temperature de refoulement elevees, surconsommation, declenchement pressostat HP, usure compresseur.",
     "Nettoyer le condenseur, verifier le ventilateur condenseur, degager la circulation d'air."},
    {CodeDefaut::F4, "F4", "Evaporateur givre ou encrasse", Gravite::ALERTE, false,
     "Degivrage inefficace (resistance, minuterie), manque d'entretien, porte souvent ouverte.",
     "Echange thermique reduit, BP basse, temperature enceinte qui remonte, retour de liquide.",
     "Lancer un degivrage manuel, controler resistance et minuterie, nettoyer l'evaporateur."},
    {CodeDefaut::F5, "F5", "Ventilateur evaporateur HS", Gravite::ALERTE, false,
     "Moteur grille, condensateur, helice bloquee par la glace, alimentation coupee.",
     "Plus de brassage d'air, prise en glace de l'evaporateur, temperature enceinte qui remonte.",
     "Controler alimentation et bobinage du moteur, liberer l'helice, remplacer le moteur."},
    {CodeDefaut::F6, "F6", "Capillaire obstrue (mauvaise detente)", Gravite::ALERTE, false,
     "Humidite (bouchon de glace), impuretes, filtre deshydrateur sature.",
     "Evaporateur sous-alimente, BP tres basse, froid insuffisant, compresseur en surchauffe.",
     "Remplacer le filtre deshydrateur, souffler ou remplacer le capillaire, tirer au vide, recharger."},
    {CodeDefaut::F7, "F7", "Compresseur inefficace (mauvaise compression)", Gravite::ALERTE, false,
     "Clapets uses ou casses, usure mecanique, manque d'huile.",
     "Debit insuffisant, BP haute et HP basse, froid insuffisant, consommation inutile.",
     "Controler le taux de compression et le courant, remplacer le compresseur si confirme."},
    {CodeDefaut::F8, "F8", "Isolation / porte / joint", Gravite::ALERTE, false,
     "Porte ouverte ou mal fermee, joint de porte abime, panneau ou isolation degrade.",
     "Entree d'air chaud et humide, givrage rapide, fonctionnement continu, remontee de temperature.",
     "Fermer la porte, controler et remplacer le joint, inspecter l'isolation."},
    {CodeDefaut::F9, "F9", "Sous-tension / coupure secteur", Gravite::CRITIQUE, false,
     "Reseau instable, chute de tension, coupure d'alimentation.",
     "Surintensite et echauffement du moteur, arret du froid, perte de marchandise si prolongee.",
     "Verifier la tension, installer un regulateur ou une protection de tension, prevoir un secours."},
    {CodeDefaut::F10, "F10", "Defaut capteur", Gravite::ALERTE, false,
     "Sonde debranchee ou coupee, convertisseur en defaut, mesure hors plage.",
     "Diagnostic non fiable sur les regles utilisant cette voie.",
     "Controler le cablage et la sonde signalee, remplacer si necessaire."},
};

}  // namespace

const char* codeVoieTexte(CodeVoie code) {
  const std::size_t i = static_cast<std::size_t>(code);
  return i < NB_VOIES ? kCodesVoies[i] : "?";
}

const Voie& voieParDefaut(CodeVoie code) {
  const std::size_t i = static_cast<std::size_t>(code);
  return kVoies[i < NB_VOIES ? i : 0];
}

Mesure mesureInvalide() { return Mesure{NAN, Qualite::INVALIDE}; }

Mesure appliquerVoie(const Voie& voie, float brute, bool defautCapteur) {
  if (defautCapteur || !std::isfinite(brute)) return mesureInvalide();
  const float v = brute * voie.gain + voie.offset;
  if (v < voie.plageMin || v > voie.plageMax) return Mesure{NAN, Qualite::HORS_PLAGE};
  return Mesure{v, Qualite::OK};
}

bool etalonnerDeuxPoints(Voie& voie, float brute1, float vraie1, float brute2,
                         float vraie2) {
  const float dBrute = brute2 - brute1;
  if (std::fabs(dBrute) < 1e-6f) return false;
  voie.gain = (vraie2 - vraie1) / dBrute;
  voie.offset = vraie1 - voie.gain * brute1;
  return true;
}

const Defaut* catalogueDefaut(CodeDefaut code) {
  const int i = static_cast<int>(code);
  if (i < 1 || i > static_cast<int>(NB_DEFAUTS)) return nullptr;
  return &kCatalogue[i - 1];
}

Installation installationParDefaut() {
  return Installation{"CF-01", "Armoire negative MR22T", "CFP La Vocation, Odza, Yaounde", "R404A",
                      Regime::NEGATIF, -18.0f, TypeDetente::CAPILLAIRE, TypeDegivrage::ELECTRIQUE,
                      "mono 230 V"};
}

ErreurInstallation validerInstallation(const Installation& i) {
  if (tableFluide(i.fluide) == nullptr) return ErreurInstallation::FLUIDE_NON_SUPPORTE;
  if ((i.regime == Regime::NEGATIF) != (i.consigneC < 0.0f))
    return ErreurInstallation::CONSIGNE_INCOHERENTE;
  if (i.detente != TypeDetente::CAPILLAIRE) return ErreurInstallation::DETENTE_NON_SUPPORTEE;
  return ErreurInstallation::AUCUNE;
}

bool modifierParametre(Parametre& p, float nouvelleValeur) {
  if (!std::isfinite(nouvelleValeur) || nouvelleValeur < p.min || nouvelleValeur > p.max)
    return false;
  p.valeur = nouvelleValeur;
  return true;
}

}  // namespace ddf

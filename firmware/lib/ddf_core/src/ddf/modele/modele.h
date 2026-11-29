// Modèle logique des données — PRD-4 (AGENTS.md).
// Vocabulaire imposé : Voie, Mesure, Defaut, Parametre. C++14, sans Arduino.
#pragma once

#include <cstddef>

namespace ddf {

// Codes de voies figés (PRD-4, entité Voie).
enum class CodeVoie : unsigned char {
  T_REF,   // refoulement compresseur
  T_LIQ,   // entrée capillaire (ligne liquide)
  T_EVI,   // sortie capillaire / entrée évaporateur
  T_ASP,   // sortie évaporateur / aspiration
  T_AMB,   // ambiance enceinte
  T_ACO,   // air entrée condenseur (DHT11)
  HR_LOC,  // humidité relative du local (DHT11)
  P_HP,    // pression haute, bar relatif
  P_BP,    // pression basse, bar relatif
  I_CMP,   // courant compresseur, A
  I_VEV,   // courant ventilateur évaporateur, A
  U_SEC,   // tension secteur, V
  PORTE,   // contact de porte (1 = ouverte)
  DEGIV,   // résistance de dégivrage alimentée (1 = oui)
  NB
};

constexpr std::size_t NB_VOIES = static_cast<std::size_t>(CodeVoie::NB);

const char* codeVoieTexte(CodeVoie code);

enum class Qualite : unsigned char { OK, INVALIDE, HORS_PLAGE };

struct Voie {
  CodeVoie code;
  const char* unite;
  float plageMin;
  float plageMax;
  float offset;  // étalonnage : valeur = brute * gain + offset
  float gain;
};

// Configuration par défaut des 14 voies, indexée par CodeVoie.
const Voie& voieParDefaut(CodeVoie code);

struct Mesure {
  float valeur;     // NAN si la mesure n'est pas OK (jamais 0 par défaut)
  Qualite qualite;
  bool estValide() const { return qualite == Qualite::OK; }
};

Mesure mesureInvalide();

// Applique étalonnage + contrôle de plage. defautCapteur = défaut signalé par
// le convertisseur (CRC DS18B20 faux, timeout DHT11, etc.).
Mesure appliquerVoie(const Voie& voie, float brute, bool defautCapteur);

// Entité Echantillon (PRD-4) : instantané de toutes les voies.
struct Echantillon {
  long ts;  // secondes UTC (RTC)
  Mesure mesures[NB_VOIES];
  const Mesure& m(CodeVoie c) const { return mesures[static_cast<std::size_t>(c)]; }
  Mesure& m(CodeVoie c) { return mesures[static_cast<std::size_t>(c)]; }
};

// Étalonnage (US-A3) : calcule offset/gain à partir de deux points de référence.
bool etalonnerDeuxPoints(Voie& voie, float brute1, float vraie1, float brute2,
                         float vraie2);

// ---------------------------------------------------------------- Défauts
enum class CodeDefaut : unsigned char {
  AUCUN, F1, F2, F3, F4, F5, F6, F7, F8, F9, F10, NB
};

constexpr std::size_t NB_DEFAUTS = 10;  // F1..F10

enum class Gravite : unsigned char { INFO, ALERTE, CRITIQUE };

struct Defaut {
  CodeDefaut code;
  const char* codeTexte;  // "F1"...
  const char* libelle;
  Gravite gravite;
  bool coupureAutorisee;  // la coupure ne passe que par la sûreté (EPIC C)
  const char* causes;
  const char* consequences;
  const char* actionDepannage;
};

// Catalogue figé F1..F10. Retourne nullptr pour AUCUN ou code invalide.
const Defaut* catalogueDefaut(CodeDefaut code);

// ------------------------------------------------------------ Installation
enum class Regime : unsigned char { POSITIF, NEGATIF };
enum class TypeDetente : unsigned char { CAPILLAIRE, THERMOSTATIQUE };
enum class TypeDegivrage : unsigned char { ELECTRIQUE, NATUREL };

// Entité Installation (PRD-4). Une seule en P1.
struct Installation {
  const char* id;
  const char* nom;
  const char* lieu;
  const char* fluide;
  Regime regime;
  float consigneC;
  TypeDetente detente;
  TypeDegivrage degivrage;
  const char* alimentation;
};

// L'armoire cible du projet (AGENTS.md) : MR22T, R404A, négatif, capillaire, dégivrage électrique.
Installation installationParDefaut();

enum class ErreurInstallation : unsigned char {
  AUCUNE, FLUIDE_NON_SUPPORTE, CONSIGNE_INCOHERENTE, DETENTE_NON_SUPPORTEE
};

// Fluide : doit disposer d'une table de saturation (ddf/modele/thermo.h, tableFluide).
// Détente : la matrice v1 est établie pour un capillaire.
ErreurInstallation validerInstallation(const Installation& i);

// -------------------------------------------------------------- Paramètres
struct Parametre {
  const char* cle;
  float valeur;
  float min;
  float max;
  float defaut;
};

// US-B4 : refuse toute valeur hors [min, max] ou non finie ; ne modifie rien si refus.
bool modifierParametre(Parametre& p, float nouvelleValeur);

}  // namespace ddf

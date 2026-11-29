// Fiche de dépannage du défaut actif — US-E5, US-B2 CA5 (AGENTS.md, PRD-3).
// Construite uniquement à partir du catalogue Defaut et de la matrice Symptome (source unique).
#pragma once

#include <string>
#include <vector>

#include "ddf/diagnostic/matrice.h"

namespace ddf {

struct MesureAControler {
  Grandeur grandeur;
  Tendance attendue;    // ce que l'on doit retrouver si le diagnostic est juste
  const char* libelle;  // ex. "Surchauffe (T aspiration - Tsat BP)"
  const char* outil;    // ex. "manifold BP + thermometre de contact"
};

const char* libelleGrandeur(Grandeur g);
const char* outilGrandeur(Grandeur g);

std::vector<MesureAControler> mesuresAControler(CodeDefaut d);

struct FicheDepannage {
  std::string titre;  // "F3 - Mauvaise condensation" ; vide pour AUCUN
  std::string causes;
  std::string consequences;
  std::vector<std::string> etapes;  // procédure pas à pas
  std::vector<MesureAControler> mesures;
};

FicheDepannage ficheDepannage(CodeDefaut d);

}  // namespace ddf

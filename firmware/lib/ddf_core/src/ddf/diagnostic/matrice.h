// Matrice symptômes -> défauts (entité Symptome, PRD-4) — US-B2 CA1/CA2.
// Source UNIQUE de la matrice : sert au firmware et à la génération du tableau du rapport.
#pragma once

#include "ddf/modele/modele.h"
#include "ddf/diagnostic/reference.h"

namespace ddf {

enum class Tendance : unsigned char { BAISSE, NORMAL, HAUSSE, INDIFFERENT };

struct VecteurSymptomes {
  Tendance t[NB_GRANDEURS];
  Tendance operator[](Grandeur g) const { return t[static_cast<std::size_t>(g)]; }
  Tendance& operator[](Grandeur g) { return t[static_cast<std::size_t>(g)]; }
};

// Seuil minimal d'écart (unités de la grandeur) pour éviter σ ≈ 0.
float plancherGrandeur(Grandeur g);

// CA1 : HAUSSE si x - moyenne > max(k·σ, plancher), BAISSE si < -seuil,
// NORMAL sinon, INDIFFERENT si la mesure est invalide.
Tendance coderSymptome(const Mesure& x, const StatGrandeur& ref, float kSigma, float plancher);

VecteurSymptomes coderSymptomes(const VecteurGrandeurs& x, const ReferenceSaine& ref, float kSigma);

// Ligne de la matrice : tendance attendue de la grandeur g pour le défaut d.
// INDIFFERENT = non discriminant. F10 n'est pas dans la matrice (règle dédiée).
Tendance tendanceAttendue(CodeDefaut d, Grandeur g);

// CA2 : part des symptômes attendus (non INDIFFERENT) effectivement observés, 0…1.
float scoreDefaut(CodeDefaut d, const VecteurSymptomes& s);

struct ResultatMatrice {
  CodeDefaut defaut;  // AUCUN si aucune anomalie ou meilleur score < seuil
  float score;
};

// Meilleur score ≥ seuil ; à égalité, le défaut le plus spécifique (plus de symptômes attendus).
ResultatMatrice evaluerMatrice(const VecteurSymptomes& s, float seuilScore);

}  // namespace ddf

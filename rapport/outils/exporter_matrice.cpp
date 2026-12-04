// Exporte la matrice symptômes -> défauts et le catalogue F1..F10 DEPUIS le cœur ddf_core
// (source unique, US-H2) : une ligne par défaut, champs séparés par des tabulations.
//   code  libelle  gravite  coupure  causes  consequences  action  t0 … t9
// t_i = B (baisse), N (normal), H (hausse), X (indifférent) pour la grandeur i (ordre de Grandeur).
// Puis une ligne SURETE par coupure de sûreté (fiche_surete.h).
// Utilisé par gen_matrice.py ; ne contient aucune donnée propre.
#include <cstdio>

#include "ddf/diagnostic/matrice.h"
#include "ddf/surete/fiche_surete.h"

using namespace ddf;

int main() {
  std::printf("NB_GRANDEURS\t%u\n", static_cast<unsigned>(NB_GRANDEURS));
  for (int i = 1; i <= static_cast<int>(NB_DEFAUTS); ++i) {
    const CodeDefaut c = static_cast<CodeDefaut>(i);
    const Defaut* d = catalogueDefaut(c);
    if (d == nullptr) continue;
    const char* gravite = d->gravite == Gravite::CRITIQUE ? "critique"
                          : d->gravite == Gravite::ALERTE ? "alerte" : "info";
    std::printf("%s\t%s\t%s\t%d\t%s\t%s\t%s", d->codeTexte, d->libelle, gravite, d->coupureAutorisee ? 1 : 0,
                d->causes, d->consequences, d->actionDepannage);
    for (std::size_t g = 0; g < NB_GRANDEURS; ++g) {
      const Tendance t = tendanceAttendue(c, static_cast<Grandeur>(g));
      std::printf("\t%c", t == Tendance::BAISSE ? 'B' : t == Tendance::HAUSSE ? 'H' : t == Tendance::NORMAL ? 'N' : 'X');
    }
    std::printf("\n");
  }
  // Fiche des 3 coupures de sûreté : SURETE  code  libelle  declenchement  causes  defauts  action
  const CauseSurete causes[] = {CauseSurete::HP_MAX, CauseSurete::I_MAX, CauseSurete::U_MIN};
  for (CauseSurete c : causes) {
    const FicheSurete* f = ficheSurete(c);
    std::printf("SURETE\t%s\t%s\t%s\t%s\t%s\t%s\n", f->code, f->libelle, f->declenchement, f->causes,
                f->defautsLies, f->action);
  }
  return 0;
}

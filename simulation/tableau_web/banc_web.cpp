// Banc du tableau de bord smartphone (US-E2) : le MÊME cœur ddf_core que le firmware, sur PC.
//   banc_web page                  -> page HTML servie par l'ESP32 sur « / »
//   banc_web depannage <1..10>     -> texte de /api/depannage pour F1..F10 (même format que main_real)
//   banc_web flux <0..10> <t0_s>   -> une ligne JSON (etatJson du contrôleur) par cycle de 10 s,
//                                     à partir de t0, jusqu'à 5400 s ; 0 = NORMAL, n = Fn
// Le rythme d'affichage (accéléré) est donné par serveur_banc.py, qui lit ce flux.
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "ddf/controleur.h"
#include "ddf/diagnostic/depannage.h"
#include "ddf/web/page_tableau.h"

using namespace ddf;

namespace {

int flux(int scenario, long t0) {
  const ParametresScenario ps;
  SourceScenario source(GenerateurScenario(static_cast<CodeDefaut>(scenario), 2024, ps));
  TableParametres parametres;
  ControleurDdf c(source, parametres, ps.courantNominalA);
  // Référence saine apprise sur 24 h simulées, comme main_sim.cpp et la campagne.
  const GenerateurScenario sain(CodeDefaut::AUCUN, 7, ps);
  ApprentissageReference apprentissage;
  for (long t = 0; t <= 24L * 3600L; t += 10) {
    const Echantillon e = sain.echantillon(t);
    apprentissage.ajouter(t, extraireGrandeurs(e, calculerGrandeurs(e, sain.courantNominal())), t >= 300, false);
  }
  ReferenceSaine ref = referenceParDefaut();
  if (apprentissage.terminer(ref) == ResultatApprentissage::ACCEPTE) c.definirReference(ref);
  for (long t = 0; t <= 5400; t += 10) {
    const ResultatCycle r = c.cycle(t);
    if (t < t0) continue;
    std::printf("%s\n", r.json.c_str());
    std::fflush(stdout);
  }
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc >= 2 && std::strcmp(argv[1], "page") == 0) {
    std::fputs(pageTableauDeBord(), stdout);
    return 0;
  }
  if (argc >= 3 && std::strcmp(argv[1], "depannage") == 0) {
    const FicheDepannage f = ficheDepannage(static_cast<CodeDefaut>(std::atoi(argv[2])));
    std::printf("%s\n", f.titre.c_str());
    for (const std::string& e : f.etapes) std::printf("- %s\n", e.c_str());
    return 0;
  }
  if (argc >= 4 && std::strcmp(argv[1], "flux") == 0) return flux(std::atoi(argv[2]), std::atol(argv[3]));
  std::fprintf(stderr, "usage : banc_web page | depannage <1..10> | flux <0..10> <t0_s>\n");
  return 2;
}

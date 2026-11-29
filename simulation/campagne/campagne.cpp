// Campagne de simulation CF-DDF (US-G2, DoD « Moteur DDF » n°1, chapitre 5 du rapport).
// Fait tourner le VRAI contrôleur (ddf_core : grandeurs, diagnostic, sûreté, journal CSV) sur les
// 11 scénarios NORMAL + F1..F10, pour plusieurs graines de bruit, avec la référence saine apprise
// sur 24 h comme sur site. Aucune logique de diagnostic ici : seulement l'orchestration et l'export.
//
// Compilation et exécution : python simulation/campagne/lancer_campagne.py
// Sorties (dossier passé en argument) :
//   resultats.csv            une ligne par (scénario, graine) : classe confirmée, délais, relais
//   normal_7j.csv            fausses alarmes sur 7 jours de fonctionnement sain, par graine
//   series/scenario_<n>.csv  journal CSV (format PRD-4) de la graine de référence, 0 à 5400 s
#include <cstdio>
#include <cstdlib>
#include <string>

#include "ddf/controleur.h"
#include "ddf/journal/journal.h"

using namespace ddf;

namespace {

const long CYCLE_S = 10;
const long JOUR_S = 24L * 3600L;
const long FIN_SCENARIO_S = 3600 + 1800;  // défaut à 3600 s, observation 30 min après
const unsigned GRAINE_APPRENTISSAGE = 7;
const unsigned GRAINE_SERIE = 2024;
const ParametresScenario PS;

const char* nomCode(CodeDefaut d) {
  static const char* noms[] = {"AUCUN", "F1", "F2", "F3", "F4", "F5", "F6",
                               "F7",    "F8", "F9", "F10"};
  const int i = static_cast<int>(d);
  return (i >= 0 && i <= 10) ? noms[i] : "?";
}

const char* nomCause(CauseSurete c) {
  switch (c) {
    case CauseSurete::HP_MAX: return "HP_MAX";
    case CauseSurete::I_MAX: return "I_MAX";
    case CauseSurete::U_MIN: return "U_MIN";
    default: return "-";
  }
}

ReferenceSaine apprendre() {
  const GenerateurScenario g(CodeDefaut::AUCUN, GRAINE_APPRENTISSAGE);
  ApprentissageReference a(JOUR_S);
  for (long t = 0; t <= JOUR_S; t += CYCLE_S) {
    const Echantillon e = g.echantillon(t);
    a.ajouter(t, extraireGrandeurs(e, calculerGrandeurs(e, g.courantNominal())), t >= 300, false);
  }
  ReferenceSaine ref = referenceParDefaut();
  if (a.terminer(ref) != ResultatApprentissage::ACCEPTE) {
    std::fprintf(stderr, "apprentissage refuse\n");
    std::exit(2);
  }
  return ref;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 3) {
    std::fprintf(stderr, "usage: campagne <dossier_sortie> <nb_graines>\n");
    return 1;
  }
  const std::string dossier = argv[1];
  const int nbGraines = std::atoi(argv[2]);
  const ReferenceSaine ref = apprendre();
  const TableParametres parametres;

  // --- 1. Scénarios F1..F10 et NORMAL sur la fenêtre 0..5400 s, nbGraines graines ---------
  FILE* res = std::fopen((dossier + "/resultats.csv").c_str(), "w");
  std::fprintf(res, "scenario;graine;classe_confirmee;delai_confirmation_s;delai_suspect_s;"
                    "relais_coupe;cause_surete;delai_coupure_s\n");
  for (int s = 0; s <= 10; ++s) {
    const CodeDefaut scen = static_cast<CodeDefaut>(s);
    for (int k = 0; k < nbGraines; ++k) {
      const unsigned graine = 100u + static_cast<unsigned>(k);
      SourceScenario source(GenerateurScenario(scen, graine, PS));
      ControleurDdf c(source, parametres, PS.courantNominalA);
      c.definirReference(ref);
      CodeDefaut confirme = CodeDefaut::AUCUN;
      long tConf = -1, tSusp = -1, tCoupe = -1;
      CauseSurete cause = CauseSurete::AUCUNE;
      for (long t = 0; t <= FIN_SCENARIO_S; t += CYCLE_S) {
        const ResultatCycle r = c.cycle(t);
        if (tSusp < 0 && t >= PS.debutDefautS && r.diagnostic.etat == EtatDiagnostic::SUSPECT)
          tSusp = t;
        if (tConf < 0 && r.diagnostic.etat == EtatDiagnostic::CONFIRME) {
          confirme = r.diagnostic.defaut;
          tConf = t;
        }
        if (tCoupe < 0 && r.surete.couperCompresseur) {
          tCoupe = t;
          cause = r.surete.cause;
        }
      }
      const long d0 = PS.debutDefautS;
      std::fprintf(res, "%s;%u;%s;%ld;%ld;%d;%s;%ld\n", s == 0 ? "NORMAL" : nomCode(scen), graine,
                   nomCode(confirme), tConf < 0 ? -1 : tConf - d0, tSusp < 0 ? -1 : tSusp - d0,
                   tCoupe >= 0 ? 1 : 0, nomCause(cause), tCoupe < 0 ? -1 : tCoupe - d0);
    }
  }
  std::fclose(res);

  // --- 2. Fausses alarmes : 7 jours de fonctionnement sain par graine -----------------------
  FILE* fa = std::fopen((dossier + "/normal_7j.csv").c_str(), "w");
  std::fprintf(fa, "graine;duree_s;confirmations;cycles_suspect;coupures\n");
  for (int k = 0; k < nbGraines; ++k) {
    const unsigned graine = 500u + static_cast<unsigned>(k);
    SourceScenario source(GenerateurScenario(CodeDefaut::AUCUN, graine, PS));
    ControleurDdf c(source, parametres, PS.courantNominalA);
    c.definirReference(ref);
    int confirmations = 0, suspects = 0, coupures = 0;
    EtatDiagnostic avant = EtatDiagnostic::AUCUN;
    bool coupeAvant = false;
    for (long t = 0; t <= 7 * JOUR_S; t += CYCLE_S) {
      const ResultatCycle r = c.cycle(t);
      if (r.diagnostic.etat == EtatDiagnostic::CONFIRME && avant != EtatDiagnostic::CONFIRME)
        ++confirmations;
      if (r.diagnostic.etat == EtatDiagnostic::SUSPECT) ++suspects;
      if (r.surete.couperCompresseur && !coupeAvant) ++coupures;
      avant = r.diagnostic.etat;
      coupeAvant = r.surete.couperCompresseur;
    }
    std::fprintf(fa, "%u;%ld;%d;%d;%d\n", graine, 7 * JOUR_S, confirmations, suspects, coupures);
  }
  std::fclose(fa);

  // --- 3. Séries temporelles (journal CSV du firmware) pour la graine de référence ---------
  for (int s = 0; s <= 10; ++s) {
    char nom[64];
    std::snprintf(nom, sizeof nom, "/series/scenario_%d.csv", s);
    FILE* f = std::fopen((dossier + nom).c_str(), "w");
    const std::string entete = enTeteCsv();  // "# cf-ddf csv v1\n<colonnes>"
    const std::size_t nl = entete.find('\n');
    std::fprintf(f, "%s\nt_s;%s\n", entete.substr(0, nl).c_str(), entete.substr(nl + 1).c_str());
    SourceScenario source(GenerateurScenario(static_cast<CodeDefaut>(s), GRAINE_SERIE, PS));
    ControleurDdf c(source, parametres, PS.courantNominalA);
    c.definirReference(ref);
    for (long t = 0; t <= FIN_SCENARIO_S; t += CYCLE_S) {
      const ResultatCycle r = c.cycle(t);  // t relatif : le défaut apparaît à 3600 s
      std::fprintf(f, "%ld;%s\n", t, r.ligneCsv.c_str());
    }
    std::fclose(f);
  }
  // --- 4. Sensibilité à la vitesse d'apparition du défaut (rampe) ---------------------------
  FILE* rp = std::fopen((dossier + "/resultats_rampe.csv").c_str(), "w");
  std::fprintf(rp, "scenario;rampe_s;graine;classe_confirmee;delai_confirmation_s\n");
  const long rampes[] = {60, 300, 900};
  for (long rampe : rampes) {
    ParametresScenario p = PS;
    p.rampeS = rampe;
    for (int s = 1; s <= 10; ++s) {
      for (int k = 0; k < 5; ++k) {
        const unsigned graine = 900u + static_cast<unsigned>(k);
        SourceScenario source(GenerateurScenario(static_cast<CodeDefaut>(s), graine, p));
        ControleurDdf c(source, parametres, p.courantNominalA);
        c.definirReference(ref);
        CodeDefaut confirme = CodeDefaut::AUCUN;
        long tConf = -1;
        for (long t = 0; t <= p.debutDefautS + 2700 && tConf < 0; t += CYCLE_S) {
          const ResultatCycle r = c.cycle(t);
          if (r.diagnostic.etat == EtatDiagnostic::CONFIRME) {
            confirme = r.diagnostic.defaut;
            tConf = t;
          }
        }
        std::fprintf(rp, "%s;%ld;%u;%s;%ld\n", nomCode(static_cast<CodeDefaut>(s)), rampe, graine,
                     nomCode(confirme), tConf < 0 ? -1 : tConf - p.debutDefautS);
      }
    }
  }
  std::fclose(rp);

  std::printf("campagne terminee : %d graines\n", nbGraines);
  return 0;
}

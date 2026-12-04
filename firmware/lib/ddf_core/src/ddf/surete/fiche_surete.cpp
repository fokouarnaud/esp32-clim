#include "ddf/surete/fiche_surete.h"

namespace ddf {

namespace {

// Seuils cités : ParametresSurete (surete.h), réglables par la page web (rôle admin).
const FicheSurete kFiches[] = {
    {CauseSurete::HP_MAX, "HP_MAX", "Haute pression excessive",
     "HP au-dessus du seuil hp_max_bar (26,0 bar en R404A), confirmee",
     "Condenseur encrasse ; ventilateur condenseur arrete ; local trop chaud ou mal aere ; "
     "surcharge en fluide ou incondensables",
     "F3, F2",
     "Nettoyer le condenseur, verifier son ventilateur et l'aeration du local ; si la HP reste "
     "haute condenseur propre, controler la charge au manifold (F2)",
     "HP HAUTE", "Nettoyer condenseur"},
    {CauseSurete::I_MAX, "I_MAX", "Surintensite compresseur",
     "Courant compresseur au-dessus du seuil i_max (8 A par defaut), confirme",
     "Compresseur qui force (HP elevee) ; grippage mecanique ; condensateur ou relais de "
     "demarrage defectueux ; tension basse",
     "F7, F3",
     "Controler condensateur et relais de demarrage, mesurer le courant au demarrage et en "
     "marche, verifier la HP ; compresseur grippe : remplacement par le frigoriste",
     "SURINTENSITE", "Verifier compresseur"},
    {CauseSurete::U_MIN, "U_MIN", "Sous-tension secteur severe",
     "Tension secteur sous le seuil u_min (180 V par defaut), confirmee",
     "Reseau instable ou delestage ; coupure partielle en amont ; prise ou cable sous-dimensionne",
     "F9",
     "Attendre le retour de la tension (rearmement automatique apres l'anti-court-cycle de "
     "5 min) ; si frequent, installer un regulateur de tension et verifier prise et cable",
     "SOUS-TENSION", "Attendre retour U"},
};

}  // namespace

const FicheSurete* ficheSurete(CauseSurete cause) {
  for (const FicheSurete& f : kFiches)
    if (f.cause == cause) return &f;
  return nullptr;
}

}  // namespace ddf

// Autorisations de l'interface web et mots de passe — US-E4 (AGENTS.md, PRD-4).
// Lecture libre ; toute écriture exige une session admin. Mots de passe jamais
// stockés en clair : SHA-256 salé et itéré (entité Utilisateur.hash_mdp).
#pragma once

#include <string>

namespace ddf {

enum class Role : unsigned char { LECTEUR, ADMIN };

enum class ActionWeb : unsigned char {
  LIRE,
  MODIFIER_PARAMETRE,
  ETIQUETER,
  BYPASS,
  APPRENTISSAGE,
  ETALONNER,
  ACQUITTER,
  GERER_CONTACTS,
  REARMER,  // US-C1 CA3 : levée du verrouillage de sûreté
};

bool autoriser(Role role, ActionWeb action);

// 200 autorisé, 401 écriture sans session valide, 403 session sans le droit.
int codeHttp(bool sessionValide, Role role, ActionWeb action);

std::string sha256Hex(const std::string& donnees);

constexpr int ITERATIONS_HACHAGE = 1000;
constexpr std::size_t LONGUEUR_MDP_MIN = 8;

std::string hacherMotDePasse(const std::string& motDePasse, const std::string& sel,
                             int iterations = ITERATIONS_HACHAGE);

struct Utilisateur {
  std::string login;
  Role role;
  std::string sel;
  std::string hashMdp;
};

// Comparaison en temps constant.
bool verifierMotDePasse(const Utilisateur& u, const std::string& motDePasse);

// Refuse un mot de passe de moins de LONGUEUR_MDP_MIN caractères.
bool changerMotDePasse(Utilisateur& u, const std::string& nouveau, const std::string& nouveauSel);

// Session web : vrai si l'en-tête Cookie contient EXACTEMENT le cookie `nom` = `jeton`
// (pas de correspondance partielle ; jeton vide = aucune session).
bool cookieSessionValide(const std::string& enTeteCookie, const std::string& nom, const std::string& jeton);

}  // namespace ddf

// Sortie relais fail-safe et supervision du watchdog — US-C1 CA2 et CA4.
// Câblage (AGENTS.md) : relais -> bobine de contacteur, contact NF en série dans la chaîne
// de sécurité. Relais NON excité = contact fermé = compresseur autorisé.
#pragma once

namespace ddf {

// Le module JQC-3FF-S-Z courant est commandé à l'état bas (« actif bas »).
enum class LogiqueRelais : unsigned char { ACTIF_BAS, ACTIF_HAUT };

// Niveau logique à écrire sur la broche : true = HAUT.
bool niveauBrocheRelais(bool couperCompresseur, LogiqueRelais logique);

// Niveau à imposer AVANT toute autre initialisation (et état de repos au reset) :
// relais non excité -> compresseur autorisé (fail-safe).
bool niveauBrocheAuDemarrage(LogiqueRelais logique);

constexpr long DELAI_WATCHDOG_MS = 8000;  // CA4 : watchdog matériel <= 8 s

// Le watchdog n'est rafraîchi que si TOUTES les tâches critiques ont signalé un cycle
// récent : une tâche bloquée provoque le reset, donc le retour au fail-safe.
class SuperviseurTaches {
 public:
  static constexpr int NB_TACHES_MAX = 8;
  explicit SuperviseurTaches(long delaiMaxMs = DELAI_WATCHDOG_MS / 2);

  int enregistrer(const char* nom);          // retourne l'identifiant, -1 si plein
  void signalerVivante(int id, long tMs);
  bool rafraichirWatchdog(long tMs) const;   // false : laisser le watchdog expirer
  const char* tacheEnDefaut(long tMs) const;  // nom de la première tâche muette, nullptr sinon

 private:
  long delaiMaxMs_;
  int nb_;
  const char* noms_[NB_TACHES_MAX];
  long dernierSignal_[NB_TACHES_MAX];
  bool signale_[NB_TACHES_MAX];
};

}  // namespace ddf

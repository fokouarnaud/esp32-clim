// Surveillance de la journalisation microSD — US-F1 CA2 (flush <= 60 s) et CA3
// (carte absente / pleine -> alarme technique, le diagnostic continue).
// La HAL rapporte l'état de la carte ; ce module décide quoi faire.
#pragma once

#include <cstdint>

namespace ddf {

enum class CauseAlarmeSd : unsigned char { AUCUNE, CARTE_ABSENTE, CARTE_PLEINE, ECRITURE_KO };

struct EtatJournalSd {
  bool alarmeTechnique;
  CauseAlarmeSd cause;
  bool ecrireAutorise;  // false : ne pas tenter d'écrire (évite de bloquer la boucle)
};

struct ParametresSd {
  std::uint64_t octetsLibresMin = 1024ULL * 1024ULL;  // < 1 Mo : carte pleine
  int echecsConsecutifsMax = 3;
  long intervalleFlushS = 60;  // CA2 : flush au plus tard toutes les 60 s
};

class SurveillanceSd {
 public:
  explicit SurveillanceSd(const ParametresSd& p = ParametresSd());

  // Appel à chaque cycle d'écriture (10 s). `ecritureOk` : résultat de la dernière écriture.
  EtatJournalSd evaluer(bool carteDetectee, std::uint64_t octetsLibres, bool ecritureOk);

  // true si un flush (fermeture/sync du fichier) doit être fait maintenant.
  bool flushDu(long t);

 private:
  ParametresSd p_;
  int echecs_;
  long dernierFlush_;
  bool flushFait_;
};

}  // namespace ddf

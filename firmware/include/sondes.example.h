// MODÈLE — copier en include/sondes.h après relevé des adresses (ignoré par git : propre à
// chaque installation). Relevé : démarrer sans sondes.h, lire sur le port série les adresses des
// sondes trouvées (en les branchant une par une), étiqueter chaque câble.
// Ordre imposé : T_REF (refoulement), T_LIQ (entrée capillaire), T_EVI (sortie capillaire),
//                T_ASP (aspiration), T_AMB (ambiance enceinte).
#pragma once

#define CF_SONDES                                     \
  {                                                   \
    {0x28, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00}, \
    {0x28, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00}, \
    {0x28, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00}, \
    {0x28, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00}, \
    {0x28, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00}, \
  }

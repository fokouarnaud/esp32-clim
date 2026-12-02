// Page du tableau de bord temps réel servie sur « / » — US-E2 (AGENTS.md, PRD-3).
// Une seule page, sans ressource externe (le smartphone est sur l'AP « CF-DDF », sans internet).
// Elle reçoit le JSON d'etatJson() par WebSocket /ws et se replie sur /api/etat si besoin.
#pragma once

namespace ddf {

const char* pageTableauDeBord();

}  // namespace ddf

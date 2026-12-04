// Portail captif du point d'accès « CF-DDF » — US-E1 (AGENTS.md, PRD-3).
// Le serveur DNS de l'ESP32 répond 192.168.4.1 à toutes les questions ; le téléphone qui vérifie
// sa connexion (generate_204, hotspot-detect.html…) est renvoyé vers le tableau de bord, et son
// système affiche « Se connecter au réseau » : aucune adresse à taper.
#pragma once

#include <string>

namespace ddf {

// URL vers laquelle rediriger la requête (hôte = en-tête Host, chemin sans paramètres), ou chaîne
// vide pour la servir normalement. Jamais de redirection pour une adresse IP (point d'accès ou WiFi
// du site) ni pour cf-ddf / cf-ddf.local, sauf sur les chemins de test de connexion des téléphones.
std::string redirectionPortail(const std::string& hote, const std::string& chemin);

}  // namespace ddf

#include "ddf/web/auth.h"

#include <cstdint>

namespace ddf {

namespace {

// ---------------------------------------------------------------- SHA-256 (FIPS 180-4)
const std::uint32_t K[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};

inline std::uint32_t rotd(std::uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }

void compresser(std::uint32_t h[8], const unsigned char bloc[64]) {
  std::uint32_t w[64];
  for (int i = 0; i < 16; ++i)
    w[i] = (static_cast<std::uint32_t>(bloc[4 * i]) << 24) |
           (static_cast<std::uint32_t>(bloc[4 * i + 1]) << 16) |
           (static_cast<std::uint32_t>(bloc[4 * i + 2]) << 8) | bloc[4 * i + 3];
  for (int i = 16; i < 64; ++i) {
    const std::uint32_t s0 = rotd(w[i - 15], 7) ^ rotd(w[i - 15], 18) ^ (w[i - 15] >> 3);
    const std::uint32_t s1 = rotd(w[i - 2], 17) ^ rotd(w[i - 2], 19) ^ (w[i - 2] >> 10);
    w[i] = w[i - 16] + s0 + w[i - 7] + s1;
  }
  std::uint32_t a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], k = h[7];
  for (int i = 0; i < 64; ++i) {
    const std::uint32_t S1 = rotd(e, 6) ^ rotd(e, 11) ^ rotd(e, 25);
    const std::uint32_t ch = (e & f) ^ (~e & g);
    const std::uint32_t t1 = k + S1 + ch + K[i] + w[i];
    const std::uint32_t S0 = rotd(a, 2) ^ rotd(a, 13) ^ rotd(a, 22);
    const std::uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
    const std::uint32_t t2 = S0 + maj;
    k = g;
    g = f;
    f = e;
    e = d + t1;
    d = c;
    c = b;
    b = a;
    a = t1 + t2;
  }
  h[0] += a; h[1] += b; h[2] += c; h[3] += d;
  h[4] += e; h[5] += f; h[6] += g; h[7] += k;
}

// Empreinte brute (32 octets) de `donnees`.
std::string sha256Brut(const std::string& donnees) {
  std::uint32_t h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
  std::string m = donnees;
  const std::uint64_t bits = static_cast<std::uint64_t>(donnees.size()) * 8u;
  m.push_back(static_cast<char>(0x80));
  while (m.size() % 64 != 56) m.push_back('\0');
  for (int i = 7; i >= 0; --i) m.push_back(static_cast<char>((bits >> (8 * i)) & 0xff));
  for (std::size_t i = 0; i < m.size(); i += 64)
    compresser(h, reinterpret_cast<const unsigned char*>(m.data() + i));
  std::string sortie(32, '\0');
  for (int i = 0; i < 8; ++i)
    for (int j = 0; j < 4; ++j) sortie[4 * i + j] = static_cast<char>((h[i] >> (24 - 8 * j)) & 0xff);
  return sortie;
}

std::string hex(const std::string& brut) {
  static const char* const chiffres = "0123456789abcdef";
  std::string s;
  for (unsigned char c : brut) {
    s.push_back(chiffres[c >> 4]);
    s.push_back(chiffres[c & 0x0f]);
  }
  return s;
}

bool egalTempsConstant(const std::string& a, const std::string& b) {
  if (a.size() != b.size()) return false;
  unsigned char diff = 0;
  for (std::size_t i = 0; i < a.size(); ++i)
    diff |= static_cast<unsigned char>(a[i] ^ b[i]);
  return diff == 0;
}

}  // namespace

bool autoriser(Role role, ActionWeb action) {
  return action == ActionWeb::LIRE || role == Role::ADMIN;
}

int codeHttp(bool sessionValide, Role role, ActionWeb action) {
  if (action == ActionWeb::LIRE) return 200;
  if (!sessionValide) return 401;
  return autoriser(role, action) ? 200 : 403;
}

std::string sha256Hex(const std::string& donnees) { return hex(sha256Brut(donnees)); }

// h0 = SHA256(sel || mdp) ; h(i) = SHA256(h(i-1) || sel) ; `iterations` hachages au total.
std::string hacherMotDePasse(const std::string& motDePasse, const std::string& sel,
                             int iterations) {
  std::string h = sha256Brut(sel + motDePasse);
  for (int i = 1; i < iterations; ++i) h = sha256Brut(h + sel);
  return hex(h);
}

bool verifierMotDePasse(const Utilisateur& u, const std::string& motDePasse) {
  return egalTempsConstant(hacherMotDePasse(motDePasse, u.sel), u.hashMdp);
}

bool changerMotDePasse(Utilisateur& u, const std::string& nouveau, const std::string& nouveauSel) {
  if (nouveau.size() < LONGUEUR_MDP_MIN || nouveauSel.empty()) return false;
  u.sel = nouveauSel;
  u.hashMdp = hacherMotDePasse(nouveau, nouveauSel);
  return true;
}

bool cookieSessionValide(const std::string& enTete, const std::string& nom, const std::string& jeton) {
  if (jeton.empty() || nom.empty()) return false;
  std::size_t debut = 0;
  while (debut <= enTete.size()) {
    std::size_t fin = enTete.find(';', debut);
    if (fin == std::string::npos) fin = enTete.size();
    std::size_t a = debut;
    while (a < fin && enTete[a] == ' ') ++a;  // espaces après « ; »
    const std::string paire = enTete.substr(a, fin - a);
    const std::size_t egal = paire.find('=');
    if (egal != std::string::npos && paire.compare(0, egal, nom) == 0 && egal == nom.size())
      return paire.compare(egal + 1, std::string::npos, jeton) == 0;
    debut = fin + 1;
  }
  return false;
}

}  // namespace ddf

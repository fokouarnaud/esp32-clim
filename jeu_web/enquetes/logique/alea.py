"""Générateur pseudo-aléatoire à graine (mulberry32), identique à la version TypeScript (NJ4)."""
from collections.abc import Callable

Alea = Callable[[], float]
_M32 = 0xFFFFFFFF


def _imul(a: int, b: int) -> int:
    """Math.imul : produit 32 bits signé."""
    r = (a * b) & _M32
    return r - (1 << 32) if r & 0x80000000 else r


def creer_alea(graine: int) -> Alea:
    etat = graine & _M32

    def suivant() -> float:
        nonlocal etat
        etat = (etat + 0x6D2B79F5) & _M32
        t = etat
        t = _imul(t ^ (t >> 15), t | 1) & _M32
        t ^= (t + (_imul(t ^ (t >> 7), t | 61) & _M32)) & _M32
        return ((t ^ (t >> 14)) & _M32) / 4294967296

    return suivant


def entier(alea: Alea, n: int) -> int:
    """Entier uniforme dans [0 ; n[."""
    return int(alea() * n)

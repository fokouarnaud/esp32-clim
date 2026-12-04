// Générateur pseudo-aléatoire à graine (mulberry32) : même graine ⇒ même manche (NJ4).
export type Alea = () => number;

export function creerAlea(graine: number): Alea {
  let a = graine >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Entier uniforme dans [0 ; n[. */
export const entier = (alea: Alea, n: number): number => Math.floor(alea() * n);

# Nano · Rechenprüfungen zum Entwurf

23.12.2026 · [Analyse](NANO_TRACE63.md) · [Arbeitspakete](NANO_BACKLOG63.md)

Drei kleine Gegenproben mit Python 3, Standardbibliothek und künstlichen Eingaben. Der unten abgedruckte Block wurde lokal mit aktiven Assertions ausgeführt. Er berührt weder Engine noch Benutzerdaten.

| Beobachtung | Ergebnis | Reichweite |
| --- | --- | --- |
| 165 × 165 Verteilungen auf vier IDs im Raster 1/8 | PASS · 27.225 Paare | Exakte Brüche, auch disjunkte Träger, gleiche Verteilungen und Nullmassen. Jede mögliche Ziehung einzeln gewichtet, kein Monte Carlo. |
| 1–4 Tokens, vier Köpfe, 1/15/16/17/63/64/65/257 Schlüssel | PASS · 19.920 Zuordnungen | Jede gültige Kombination genau einmal. Ganze Testakkumulatoren, Gewichtung und Maskierung stimmen. |
| Sieben Zellzahlen × fünf Verteilungen | PASS · 35 Fälle, je zwei Aufteilungen und eine Untergrenze | Stabile Ordnung mit absoluter ID und Grenzgleichständen. Gleichwertig zur global sortierten Auswahl im Modell. |

**Warum die Auswahl exakt sein kann.** Liegt eine ID nicht in den ersten k ihres eigenen Teilbereichs, gibt es bereits dort mindestens k nach derselben vollständigen Ordnung bessere IDs. Sie kann global nicht aufsteigen. Für eine Stichprobe aus unterschiedlichen, neu bewerteten IDs ist der k-te Score höchstens der k-te Gesamtscore. Alle Gleichstände an der Schranke müssen weiterlaufen. Die absteigende Scoreordnung wird im Test durch aufsteigende negative Werte dargestellt. Werden Kandidatenpuffer gekürzt, ist der Beweis hinfällig.

**Offen.** Kein HIP-Lauf, keine WMMA-Rundungsprüfung, keine Messung. Die Modellordnung ist eine Referenz für Mengen und Ties. Die physische Reihenfolge des vorhandenen GPU-Gathers muss separat geprüft werden. Keine NaN-, Signed-zero-, Race-, Speichergrenzen- oder RNG-Tests des realen Codes. Der Samplertest setzt voraus, dass q beim Ziehen und bei der Korrektur gleich ist und p vollständig bleibt. Er prüft keine bedingte Wiederholung, Stopplogik oder Tool-Grammatik.

<details>
<summary>Vollständiger Prüfblock</summary>

```python
from fractions import Fraction as F
from itertools import product
from heapq import nsmallest
from random import Random
r = Random(63)
P = [tuple(F(i,8) for i in v) for v in product(range(9),repeat=4) if sum(v)==8]
for p,q in product(P,repeat=2):
    out = [F(0)]*4
    res = [max(i-j,F(0)) for i,j in zip(p,q)]
    for x,mass in enumerate(q):
        if not mass: continue
        take = min(F(1),p[x]/mass)
        out[x]+=mass*take
        if take < 1:
            assert sum(res)>0
            for y in range(4):
                out[y]+=mass*(1-take)*res[y]/sum(res)
    assert tuple(out)==p
print("p,q pairs",len(P)**2)
count=0
for T,K in product(range(1,5),(1,15,16,17,63,64,65,257)):
    # Surrogate accumulators after dot products, small signed integers
    A = {(t,h,k):r.randrange(-10,11) for t,h,k in product(range(T),range(4),range(K))}
    w = [[r.randrange(-7,8) for h in range(4)] for t in range(T)]
    mask = {(t,k):r.choice([0,0,-1,-float("inf")]) for t,k in product(range(T),range(K))}
    ref = {(t,k):sum(max(A[t,h,k],0)*w[t][h] for h in range(4))+mask[t,k] for t,k in mask}
    got = {}
    seen = set()
    for base,lane in product(range(0,K,16),range(32)):
        key = base+lane%16
        if key>=K: continue
        acc = [None]*8
        for l in range(8):
            row = 2*l+lane//16
            t,h = 2*(row//8)+row%2,(row%8)//2
            if t<T:
                assert (t,h,key) not in seen
                seen.add((t,h,key))
                acc[l] = A[t,h,key]
        for t in range(lane//16,T,2):
            assert (t,key) not in got
            got[t,key]=sum(max(acc[4*(t//2)+h],0)*w[t][h] for h in range(4))+mask[t,key]
    assert seen==set(A) and got==ref
    count+=len(seen)
print("WMMA mappings",count)
ncase=0
for n in (131071,131072,131073,131328,134073,134144,262144):
    for typ in ("ties","tail","masked","mixed","flat"):
        def rank(i):
            score = {"ties":i%9,"tail":i,"masked":-float("inf") if i%7 else 1,
                     "mixed":r.random() if i%191 else -float("inf"),"flat":1}[typ]
            return (-score,i)
        vals=[rank(i) for i in range(n)]
        k=2048
        ref=sorted(vals)[:k]
        for width in (131072,(n+1)//2):
            parts=[nsmallest(k,vals[j:j+width]) for j in range(0,n,width)]
            assert nsmallest(k,sum(parts,[]))==ref
        # A previous winner list is safe only as a set of unique IDs,
        # all rescored under the current query. Keep every tie.
        ids=set(range(0,n,11)) | set(range(k))
        pivot=nsmallest(k,[vals[i] for i in ids])[-1][0]
        candidates=[v for v in vals if v[0]<=pivot]
        assert nsmallest(k,candidates)==ref
        ncase+=1
print("split cases",ncase)
```

</details>

Erhaltene Ausgabe

```text
p,q pairs 27225
WMMA mappings 19920
split cases 35
```

SHA-256 des Python-Blocks in UTF-8 mit LF und einem abschließenden Zeilenumbruch ist `5e724a445548adf6e1839b51f028ef4d5ee2d88c9ca60ba243c10e398afb5511`.

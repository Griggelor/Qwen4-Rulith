# Nano · Reproduzierbare Gegenproben für den Mehrschrittentwurf

23.12.2026 · [Auswertung und Quellen](NANO_MULTISTEP63.md) · [Entwicklungspakete](NANO_BACKLOG63.md) · [Frühere CPU-Prüfungen](NANO_PROOFS63.md)

**PASS** für die folgenden synthetischen Rechnungen mit Python 3.12.16 und NumPy 2.3.5. Der Ausgabeabschnitt wurde in einem zweiten Lauf reproduziert. **NOT_RUN** für Modellgewichte, reale Zielverteilung, GPU-Kernel, Windows, ROCm und Studio. Dieser Anhang ist eine Prüfhilfe für die Entwicklung. Studio benötigt dafür keine zusätzlichen Dateien.

## Was geprüft wurde

1. **Lässt eine sichere Schranke überhaupt Zeilen weg?** 262.144 × 3.072 ganzzahlige Gewichte in Blöcken zu 256 Zeilen, vier gleichzeitige Eingaben. Fester Seed 6323. Abgeschnittene Normalverteilung mit Standardabweichung 36, Eingaben gleichverteilt von −100 bis 100. Gruppen von 32 mit ganzzahligen Skalen 1–3. Im ersten Versuch Gitter mit ungeraden Stufen und Schrittparametern 29/18/6. Für jede Zeile ist `w·x ≤ ŵ·x + ‖w−ŵ‖₂ ‖x‖₂`. Ein Ausschluss gelingt nur bei strikt positiver Lücke, deren Quadrat größer ist als das Produkt der quadrierten Normen. Das bekannte exakte Maximum ist eine absichtlich optimistische Schranke. Selbst damit blieben bei 1/2 Bit alle Zeilen, bei 4 Bit je nach Spalte rund 81–90 %. Das Gitter bildet Basalts Anpassung an reale Gewichte nicht nach.
2. **Alternative ohne Verlust der niedrigen Bits.** 4–7 höhere Bits des vorzeichenbehafteten Wertes lesen und die Intervallmitte in doppelten Einheiten ausdrücken. Für den Anfang die besten k der Näherung exakt berechnen. Deren kleinster exakter Wert ist eine sichere Untergrenze für den wahren Rang k. Für min-p 0,005 werden bei Temperatur 1, ohne weitere Filter, 2¹⁷ Einheiten pro Logit angenommen und die Marge nach oben gerundet. Für jede Spalte prüft der Test, ob alle tatsächlich benötigten IDs enthalten sind. Die Vereinigung über vier Spalten inklusive Startmenge bestimmt die ideale Datenmenge. `48 + 96b + 1 + 816f` MiB für Skalen, b höhere Bits, eine angenommene 4-Byte-Schranke pro Zeile und eine einmalige vollständige Nachrechnung des Anteils f. Kein Aufschlag für Indizes, Packung oder schlecht ausgelastete Speichertransaktionen. Ergebnis bei sechs höheren Bits mit Greedy 631,01 MiB, bei min-p 770,73 MiB. Bei sieben höheren Bits im min-p-Fall 736,40 MiB. Andere Verteilungen, Skalen und Abfragezahlen können das Ergebnis umkehren.
3. **Zweig mit serieller Zielziehung.** Drei Baumformen, sechs Anfangszustände, alle 3⁵ Ausgaben mit exakten Brüchen ergeben 4.374 Fälle. Ein kleines rekurrentes Modell wird pro Kind aus dem richtigen Elternzustand fortgeschrieben. An jedem Knoten Vergleich gegen serielles Nachspielen. Bei fehlendem Kind das gezogene Token ausgeben und neu beginnen. Für jede 5er-Folge muss die Wahrscheinlichkeit exakt der seriellen entsprechen. Zusätzlich Erwartungswert der ersten Runde gegen die Summe erreichbarer Pfadmassen. Ein absichtlich falscher Auswahlweg bevorzugt aus zwei fairen Ziehungen die Null und meldet anschließend weiter q=½. Er produziert ¾ Nullen bei fairem Ziel.
4. **Regel und Budgets.** Für drei künstliche Verteilungen wird jeweils eine andere vierte Prüfzeile optimal, sofern alle gleich viel kosten. Reihenfolge der Spalten ist Kette, zweite Möglichkeit am Anker, zweite Möglichkeit nach A. Die weiteren Zeilen rechnen Zeit, Einmalverkehr, Bildkosten und Draft-KV aus [Abschnitten 1, 3 und 7](NANO_MULTISTEP63.md) nach. Keine der Millisekundenangaben ist ein lokaler GPU-Messwert.

Die Skalarprodukte passen durch die gewählten Grenzen in vorzeichenbehaftete 32 Bit. Für den verdoppelten Mittelpunkt gilt z. B. `256 × 3 × 300 × 3072 < 2³¹`. Quadrate der Lücken und Produkte der Normquadrate werden in 64 Bit ausgewertet. Das belegt keine Rundungsgrenze für die Q8_0/Q8_1-Produktion auf HIP. Vor einem Eingriff ins Ziel sind echte Tensoren, FP32-Fehlergrenzen und die aktive Samplerkette zwingend separat zu prüfen.

## Ausgeführter Prüfblock

Erster Python-Block unverändert mit LF und abschließendem Zeilenumbruch, SHA-256 `e6227b32953f526f3ce0e91eac93eba58199230dcc233af6d1bbfab94dd49412`. Assertions aktiv. Ein Aufruf mit `python paper.py`. Die vollständige Matrix wird in Teilstücken erzeugt.

```python
"""CPU-only planning checks. Synthetic data, no model files or HIP calls."""
from fractions import Fraction as F
from itertools import product, permutations
from math import ceil, log
import numpy as np

def screen():
    # Fixed integer test, random integer scales for 32-value groups. Each
    # group's signed odd grid uses 1, 2 or 4 bits. Not Basalt's fitting code.
    rng=np.random.default_rng(6323)
    dim,n=3072,262144
    x=rng.integers(-100,101,size=(4,dim),dtype=np.int32)
    x*=rng.integers(1,4,size=(4,dim//32),dtype=np.int32).repeat(32,axis=1)
    x2=(x*x).sum(axis=1)
    dots=[]
    parts={b:[] for b in (1,2,4)}
    planes={b:[] for b in (4,5,6,7)}
    for _ in range(n//256):
        w=np.clip(np.rint(rng.normal(0,36,(256,dim))),-127,127).astype(np.int32)
        scale=rng.integers(1,4,size=(256,dim//32),dtype=np.int32).repeat(32,axis=1)
        dots.append((w*scale) @ x.T)
        for b,step in [(1,29),(2,18),(4,6)]:
            s=np.sign(w)
            s[s==0]=1
            g=s*step*np.minimum(2*(np.abs(w)//(2*step))+1,2**b-1)
            parts[b].append(((g*scale)@x.T,(((w-g)*scale)**2).sum(axis=1)))
        # Lossless storage experiment. The midpoint is kept in twice units.
        for b in planes:
            step=2**(8-b)
            mid2=2*(w//step)*step+step-1
            planes[b].append(((mid2*scale)@x.T,(((2*w-mid2)*scale)**2).sum(axis=1)))
    logits=np.vstack(dots)
    for bits,blocks in parts.items():
        coarse=np.vstack([b[0] for b in blocks])
        residual=np.concatenate([b[1] for b in blocks])
        # Exact integer Cauchy bound. Use the true best as an oracle pivot.
        # This is deliberately optimistic for an argmax-only screen.
        gap=np.maximum(logits.max(axis=0)-coarse,0).astype(np.int64)
        keep=gap**2<=residual[:,None]*x2[None,:]
        assert np.all(keep[logits.argmax(axis=0),np.arange(4)])
        print("screen",bits,"retained",keep.sum(axis=0).tolist(),"of",n)
    # Obtain an exact incumbent from the highest midpoint per column.
    for bits,blocks in planes.items():
        coarse=np.vstack([b[0] for b in blocks])
        residual=np.concatenate([b[1] for b in blocks])
        # Re-evaluate the highest k coarse rows. Each alternative
        # compares actual winners against a conservative interval.
        for mode,k,margin in (("greedy",1,0),("top20",20,0),
                              ("minp",1,ceil(-log(.005)*2**17))):
            ids=np.argpartition(coarse,-k,axis=0)[-k:]
            ref=np.partition(logits,-k,axis=0)[-k]-margin
            pivot=np.take_along_axis(logits,ids,axis=0).min(axis=0)-margin
            gap=np.maximum(2*pivot-coarse,0).astype(np.int64)
            keep=gap**2<=residual[:,None]*x2[None,:]
            assert np.all(keep[logits>=ref])
            keep[ids,np.arange(4)]=True
            union=np.count_nonzero(np.any(keep,axis=1))/n
            # Re-read complete candidates for the exact path.
            mib=48+96*bits+1+816*union
            print("planes",bits,mode,"union",round(union,6),"MiB",round(mib,2))

def target_path():
    # 3 symbols. Whenever no child matches, return that draw and restart.
    # No attempt to reuse a probability after changing the prefix.
    states=list(permutations((F(1,2),F(1,3),F(1,6))))
    trees=[{(0,),(0,1),(0,1,2)}, {(0,),(0,1),(2,)}, {(0,),(0,1),(0,2)}]
    cases=0
    for seed,tree in product(range(len(states)),trees):
        def p(hist):
            return states[(seed+sum((j+1)*(i+1) for j,i in enumerate(hist)))%len(states)]
        # Small path-dependent recurrent state. Compare branching with
        # replay from the committed prefix at every visited node.
        def advance(s,depth,tok):
            return (s+(depth+1)*(tok+1))%len(states)
        def verify(prefix):
            graph={(): (seed+sum((j+1)*(i+1)
                                  for j,i in enumerate(prefix)))%len(states)}
            for path in sorted(tree,key=lambda path:(len(path),path)):
                assert path[:-1] in graph
                graph[path]=advance(graph[path[:-1]],len(prefix)+len(path)-1,path[-1])
                assert states[graph[path]]==p(prefix+path)
            return graph
        def prefix_mass(h):
            m=F(1)
            for i,tok in enumerate(h):
                m*=p(h[:i])[tok]
            return m
        out={}
        def visit(h,node,prob,graph):
            if len(h)==5:
                out[h]=out.get(h,0)+prob
                return
            assert states[graph[node]]==p(h)
            for tok,v in enumerate(states[graph[node]]):
                new=node+(tok,)
                if new in graph:
                    visit(h+(tok,),new,prob*v,graph)
                else:
                    visit(h+(tok,),(),prob*v,verify(h+(tok,)))
        visit((),(),F(1),verify(()))
        assert sum(out.values())==1
        for seq in product(range(3),repeat=5):
            assert out[seq]==prefix_mass(seq)
            cases+=1
        cost=sum((1+sum(seq[:j] in tree for j in (1,2,3)))*pr for seq,pr in out.items())
        assert cost==1+sum(prefix_mass(n) for n in tree)
    print("path cases",cases)
    # Choose the zero-preferred sample from two iid fair draws but report
    # the original q. If p=q, verification accepts it unconditionally.
    biased=F(sum(min(a,b)==0 for a,b in product(range(2),repeat=2)),4)
    assert biased==F(3,4)
    print("bad selection P(0)",biased)
    # A missing lower-probability sibling is not a new token draw.
    # A second branch reusing the state AFTER its sibling is wrong.
    assert advance(seed,0,2)!=advance(advance(seed,0,0),1,2)

def planner():
    # Exact expected length on artificial 4-row trees. Last slot can
    # extend the chain or supply a sibling at either of two depths.
    for a,b,c,u,v in [(0.96,0.94,0.95,0.03,0.05),(.48,.84,.83,.44,.10),(.91,.52,.52,.04,.45)]:
        assert max(a+u,b+v)<=1
        print("tree Y", [round(1+a+a*b+d,4) for d in (a*b*c,u,a*v)])
    # Simple economic upper envelopes, not timings.
    for ms in (30,35,40,42.5,50,60,68.904):
        print("ms",ms,"needed Y",*[round(ms*rate/1000,3) for rate in (70,90,100,130)])
    for rows in (3,4,8,16,32):
        # pessimistic overlap of experts, optimistic one read.
        gb=4.582+.936*rows
        print("rows",rows,"GB",round(gb,3),"ideal ms",round(gb/0.256,3))
    n=134073
    images=9.199612+8.880321
    for rate in (2000,2500,3000):
        s=n/rate-images
        throughput=(n-7017)/s
        print("PP",rate,"total,remaining,other/s,linear TOP/s",
              *[round(v,3) for v in (n/rate,s,throughput,throughput*10.293/1000)])
    for span in (16384,131072,134073,262144):
        kv=lambda n:4*1024*(4*n[0]+n[1])/2**20
        spans=(4096,span)
        print("span",span,"KV MiB",kv(spans),"aligned+16",kv(tuple(ceil((v+16)/128)*128 for v in spans)))
    for n in (134073,16400,2048):
        print("rows",n,"tap MiB BF16",round(n*5*3072*2/2**20,3),
              "FC+5KV TF",round(n*2*(5*3072*3072+5*3072*2048)/1e12,4))

if __name__=="__main__":
    screen()
    target_path()
    planner()
```

## Erhaltene Standardausgabe

```text
screen 1 retained [262144, 262144, 262144, 262144] of 262144
screen 2 retained [262144, 262144, 262144, 262144] of 262144
screen 4 retained [211347, 232914, 236546, 234815] of 262144
planes 4 greedy union 1.0 MiB 1249.0
planes 4 top20 union 1.0 MiB 1249.0
planes 4 minp union 1.0 MiB 1249.0
planes 5 greedy union 0.423576 MiB 874.64
planes 5 top20 union 0.842396 MiB 1216.39
planes 5 minp union 0.95673 MiB 1309.69
planes 6 greedy union 0.007366 MiB 631.01
planes 6 top20 union 0.064289 MiB 677.46
planes 6 minp union 0.178593 MiB 770.73
planes 7 greedy union 0.000305 MiB 721.25
planes 7 top20 union 0.004055 MiB 724.31
planes 7 minp union 0.018867 MiB 736.4
path cases 4374
bad selection P(0) 3/4
tree Y [3.7197, 2.8924, 2.9104]
tree Y [2.2179, 2.3232, 1.9312]
tree Y [2.6293, 2.4232, 2.7927]
ms 30 needed Y 2.1 2.7 3.0 3.9
ms 35 needed Y 2.45 3.15 3.5 4.55
ms 40 needed Y 2.8 3.6 4.0 5.2
ms 42.5 needed Y 2.975 3.825 4.25 5.525
ms 50 needed Y 3.5 4.5 5.0 6.5
ms 60 needed Y 4.2 5.4 6.0 7.8
ms 68.904 needed Y 4.823 6.201 6.89 8.958
rows 3 GB 7.39 ideal ms 28.867
rows 4 GB 8.326 ideal ms 32.523
rows 8 GB 12.07 ideal ms 47.148
rows 16 GB 19.558 ideal ms 76.398
rows 32 GB 34.534 ideal ms 134.898
PP 2000 total,remaining,other/s,linear TOP/s 67.037 48.957 2595.28 26.713
PP 2500 total,remaining,other/s,linear TOP/s 53.629 35.549 3574.082 36.788
PP 3000 total,remaining,other/s,linear TOP/s 44.691 26.611 4774.555 49.144
span 16384 KV MiB 128.0 aligned+16 130.5
span 131072 KV MiB 576.0 aligned+16 578.5
span 134073 KV MiB 587.72265625 aligned+16 590.0
span 262144 KV MiB 1088.0 aligned+16 1090.5
rows 134073 tap MiB BF16 3927.92 FC+5KV TF 21.0879
rows 16400 tap MiB BF16 480.469 FC+5KV TF 2.5795
rows 2048 tap MiB BF16 60.0 FC+5KV TF 0.3221
```

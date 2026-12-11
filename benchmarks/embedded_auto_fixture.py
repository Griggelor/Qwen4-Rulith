"""Synthetic test fixture only, not a physical log or runtime attestation."""
from support_report import summarize
from test_integer_paths import DD,FD,DPP
from test_pair_decode import PAIR,WAVE,DEF
from test_runtime_evidence import AUTO,MOE,DEFAULT,MTP,REQ,PLE
from test_lowbit_paths import LD

def profile_support(mode):
    group=[AUTO,MOE,DEFAULT,REQ,PLE,DEF.replace("family=0","family=1"),
           DD.replace("family=0","family=1"),FD.replace("family=0","family=1"),
           WAVE,PAIR,DPP,LD.replace("family=0 enabled=1","family=1 enabled=0")]
    if mode=="off":
        group[0]=group[0].replace("mtp=1","mtp=0").replace("4294905855","4294903807")
        group[3]=REQ.replace("drafted=800 accepted=400 verifies=112","drafted=0 accepted=0 verifies=0").replace("clone_kept=5 clone_skipped=110 restores=2","clone_kept=0 clone_skipped=0 restores=0")
    else:
        group.append(MTP)
    return summarize(group)

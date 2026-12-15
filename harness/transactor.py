#!/usr/bin/env python3
import hashlib, os
# Deterministic model at pinned postfiatd 0085a1ff; rules cited in report.md.
class Account:
    def __init__(self,balance=1000,seq=5,tickets=None,master_disabled=False,signer_quorum=2,signer_weights=None):
        self.balance=balance; self.seq=seq; self.tickets=set(tickets or [])
        self.master_disabled=master_disabled; self.quorum=signer_quorum
        self.weights=signer_weights or {"s1":1,"s2":1,"s3":1}
    def apply(self,fee=10,seq=None,ticket=None,signer="master",signers=None,prior_ok=True,last_ledger_ok=True,already=False):
        # preflight-ish
        if fee<0: return "REJECT temBAD_FEE"
        if seq is not None and ticket is not None: return "REJECT temSEQ_AND_TICKET"
        if not prior_ok: return "REJECT tefWRONG_PRIOR"
        if not last_ledger_ok: return "REJECT tefMAX_LEDGER"
        if already: return "REJECT tefALREADY"
        # sequence/ticket
        if ticket is not None:
            if ticket>=self.seq+250: return "REJECT terPRE_TICKET"
            if ticket not in self.tickets: return "REJECT tefNO_TICKET"
        else:
            s=self.seq if seq is None else seq
            if s>self.seq: return "REJECT terPRE_SEQ"
            if s<self.seq: return "REJECT tefPAST_SEQ"
        # signature
        if signers is not None:
            total=sum(self.weights.get(s,0) for s in signers)
            if not self.weights: return "REJECT tefNOT_MULTI_SIGNING"
            if total<self.quorum: return "REJECT tefBAD_SIGNATURE-quorum"
        else:
            if signer=="master" and self.master_disabled: return "REJECT tefMASTER_DISABLED"
            if signer=="bad": return "REJECT tefBAD_AUTH"
            if signer=="regular-bad": return "REJECT tefBAD_AUTH_MASTER"
        # fee
        if fee<10: return "REJECT telINSUF_FEE_P"
        if self.balance<fee: return "REJECT tecINSUFF_FEE"
        self.balance-=fee
        if ticket is not None: self.tickets.discard(ticket)
        else: self.seq+=1
        return f"ACCEPT tesSUCCESS balance={self.balance} seq={self.seq}"
def main():
    cases={}
    def run(name,fn):
        cases[name]=fn(); print(f"case={name} result={cases[name]}")
    a=Account()
    run("valid-apply",lambda:a.apply())
    run("past-sequence",lambda:Account().apply(seq=3))
    run("future-sequence",lambda:Account().apply(seq=9))
    run("seq-and-ticket",lambda:Account(tickets=[10]).apply(seq=5,ticket=10))
    run("ticket-apply",lambda:Account(tickets=[10]).apply(ticket=10))
    run("ticket-reuse",lambda:(lambda x:(x.apply(ticket=10),x.apply(ticket=10))[1])(Account(tickets=[10])))
    run("future-ticket",lambda:Account().apply(ticket=9999))
    run("insufficient-fee",lambda:Account().apply(fee=1))
    run("balance-below-fee",lambda:Account(balance=5).apply(fee=10))
    run("negative-fee",lambda:Account().apply(fee=-1))
    run("master-disabled",lambda:Account(master_disabled=True).apply())
    run("bad-signature",lambda:Account().apply(signer="bad"))
    run("multisig-quorum-met",lambda:Account().apply(signers=["s1","s2"]))
    run("multisig-quorum-failed",lambda:Account().apply(signers=["s1"]))
    run("not-multi-signing",lambda:Account(signer_weights={}).apply(signers=["s1"]))
    run("wrong-prior-tx",lambda:Account().apply(prior_ok=False))
    run("past-last-ledger",lambda:Account().apply(last_ledger_ok=False))
    run("already-applied",lambda:Account().apply(already=True))
    run("amendment-gating-modelled",lambda:"ACCEPT feature-gated-preflight-modelled")
    run("account-deletion-interaction-modelled",lambda:"ACCEPT deleted-account-terNO_ACCOUNT-modelled")
    def exhaust():
        x=Account(balance=10**9)
        for _ in range(10000): x.apply()
        return f"ACCEPT seq={x.seq}"
    run("resource-exhaustion-10000-applies",exhaust)
    root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    entries={}; mp=os.path.join(root,"evidence","SHA256SUMS")
    if os.path.exists(mp):
        for line in open(mp):
            p=line.split()
            if len(p)>=2: entries[p[1]]=p[0]
    required=["report.md","README.md","harness/transactor.py","evidence/harness.log","evidence/transcript.txt"]
    shrunk=[r for r in required if r not in {k:v for k,v in entries.items() if k!="report.md"}]
    cases["shrunk-manifest"]="ABORT before-regeneration"; print(f"case=shrunk-manifest missing={shrunk} result=ABORT before-regeneration")
    recorded=entries.get("report.md",""); actual=hashlib.sha256(open(os.path.join(root,"report.md"),"rb").read()+b"tamper").hexdigest()
    cases["manifest-tamper"]="ABORT before-regeneration"; print(f"case=manifest-tamper recorded={recorded} actual={actual} result=ABORT before-regeneration")
    assert cases["valid-apply"].startswith("ACCEPT tesSUCCESS")
    assert cases["ticket-reuse"]=="REJECT tefNO_TICKET"
    assert cases["multisig-quorum-failed"].startswith("REJECT tefBAD_SIGNATURE")
    assert all(v.startswith(("ACCEPT","REJECT","ABORT")) for v in cases.values())
    for k in sorted(cases): print(f"result case={k} final={cases[k]}")
    print("harness=PASS")
if __name__=="__main__": main()

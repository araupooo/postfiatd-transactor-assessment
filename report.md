# Postfiatd transactor fee sequence signature safety assessment

Pinned upstream: postfiatorg/postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. All file:line citations are at this commit, verified in a local checkout of the pinned commit.

Labels: [source-derived] = read directly from pinned source; [modelled] = deterministic harness model of that source, not a live node run; [unsupported] = not established by this pack.

## Source inventory [source-derived]
- Preflight `src/xrpld/app/tx/detail/Transactor.cpp#L164-L292`: malformed/disabled/bad-signer/bad-source/invalid-account/bad-fee/invalid-flag rejections before any state access.
- Fee `Transactor.cpp#L331-L479`: calculateBaseFee/calculateOwnerReserveFee/minimumFee; checkFee temBAD_FEE, telINSUF_FEE_P (below base), terNO_ACCOUNT, tecINSUFF_FEE (balance), terINSUF_FEE_B; payFee deducts and burns.
- Sequence/ticket `Transactor.cpp#L480-L662`: terNO_ACCOUNT, temSEQ_AND_TICKET, terPRE_SEQ, tefPAST_SEQ, terPRE_TICKET, tefNO_TICKET; prior-tx tefWRONG_PRIOR, last-ledger tefMAX_LEDGER, already-applied tefALREADY; consumeSeqProxy increments sequence or deletes ticket (tefBAD_LEDGER on inconsistency).
- Signature `Transactor.cpp#L708-L1030`: checkSign dispatch, checkSingleSign tefMASTER_DISABLED/tefBAD_AUTH/tefBAD_AUTH_MASTER, checkMultiSign tefNOT_MULTI_SIGNING and quorum tefBAD_SIGNATURE.
- Apply `Transactor.cpp#L663-L707`: preCompute/apply with non-null account assertion except zero pseudo account.

## Harness cases [modelled]
Deterministic model in `harness/transactor.py`, unedited output in `evidence/harness.log`, fresh-clone transcript in `evidence/transcript.txt`. 23 cases:
valid-apply, past-sequence, future-sequence, seq-and-ticket, ticket-apply, ticket-reuse, future-ticket, insufficient-fee, balance-below-fee, negative-fee, master-disabled, bad-signature, multisig-quorum-met, multisig-quorum-failed, not-multi-signing, wrong-prior-tx, past-last-ledger, already-applied, amendment-gating-modelled, account-deletion-interaction-modelled, resource-exhaustion-10000-applies, shrunk-manifest, manifest-tamper (full SHA-256 digests printed).

## Findings
1. **HIGH** [source-derived] Replay protection is layered: sequence/ticket consumption, prior-tx hash, last-ledger bound and already-applied detection (Transactor.cpp#L480-L662). Weakening any one reopens replay windows. Remediation: keep all four; test each independently.
2. **MEDIUM** [modelled] Fee failures split by stage: below-base telINSUF_FEE_P (retryable, no claim) vs balance tecINSUFF_FEE (claimed). Clients misreading this lose fees. Remediation: surface stage in wallet errors.
3. **MEDIUM** [source-derived] Multisig quorum failure and bad signature share tefBAD_SIGNATURE; master-disabled is distinct. Remediation: signers should pre-verify quorum weight before submitting.
4. **LOW** [modelled] Tickets are single-use and bounded ahead of sequence; reuse is tefNO_TICKET. Remediation: none.
5. **INFO** [unsupported] Delegate/batch signature paths, fee escalation under load, and live reserve values are not measured here.

## Claim-to-evidence index
- Preflight: [source-derived] Transactor.cpp#L164-L292; cases negative-fee, amendment-gating-modelled.
- Fee: [source-derived] Transactor.cpp#L331-L479; cases valid-apply, insufficient-fee, balance-below-fee.
- Sequence/ticket: [source-derived] Transactor.cpp#L480-L662; cases past-sequence, future-sequence, seq-and-ticket, ticket-apply, ticket-reuse, future-ticket.
- Prior/last-ledger: [source-derived] Transactor.cpp#L552-L581; cases wrong-prior-tx, past-last-ledger, already-applied.
- Signature: [source-derived] Transactor.cpp#L708-L1030; cases master-disabled, bad-signature, multisig-quorum-met, multisig-quorum-failed, not-multi-signing.
- Account deletion: [modelled] case account-deletion-interaction-modelled.
- Resource exhaustion: [modelled] case resource-exhaustion-10000-applies.
- Manifest guards: [modelled] cases shrunk-manifest, manifest-tamper, full digests in evidence/harness.log.

## Reproduction
`git clone <repo> && cd <repo> && sha256sum -c evidence/SHA256SUMS && bash run_all.sh; echo exit=$?` — see `evidence/transcript.txt`. CI verifies the committed manifest before regeneration. Exit 0, `harness=PASS`.

pragma circom 2.0.0;

/*
 * Blockchain transaction validation (Groth16-compatible).
 *
 * Private:  sender_balance_before, transfer_amount, fee, sender_balance_after
 * Public:   state_commitment, valid (1 = balance + commitment constraints hold)
 *
 * Constraints:
 *   1) sender_balance_after = sender_balance_before - transfer_amount - fee
 *   2) state_commitment binds the transition (research-grade algebraic commitment)
 *   3) valid = 1
 */

template TransactionValidation() {
    signal input sender_balance_before;
    signal input transfer_amount;
    signal input fee;
    signal input sender_balance_after;

    signal input state_commitment;
    signal output valid;

    signal computed_after;
    signal computed_commitment;

    computed_after <== sender_balance_before - transfer_amount - fee;
    sender_balance_after === computed_after;

    computed_commitment <== sender_balance_before + transfer_amount * 7 + fee * 13 + sender_balance_after * 17;
    state_commitment === computed_commitment;

    valid <== 1;
}

component main {public [state_commitment]} = TransactionValidation();

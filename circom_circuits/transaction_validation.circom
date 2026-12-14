
pragma circom 2.0.0;
include "../node_modules/circomlib/circuits/poseidon.circom";

template TransactionValidation() {
    signal input sender_balance_before;
    signal input transfer_amount;
    signal input fee;
    signal input sender_balance_after;
    signal input state_commitment;

    signal computed_after;
    computed_after <== sender_balance_before - transfer_amount - fee;
    sender_balance_after === computed_after;

    component state_hash = Poseidon(4);
    state_hash.inputs[0] <== sender_balance_before;
    state_hash.inputs[1] <== transfer_amount;
    state_hash.inputs[2] <== fee;
    state_hash.inputs[3] <== sender_balance_after;

    state_commitment === state_hash.out;
}

component main {public [state_commitment]} = TransactionValidation();

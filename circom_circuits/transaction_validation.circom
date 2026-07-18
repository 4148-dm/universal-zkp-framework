pragma circom 2.0.0;
include "../node_modules/circomlib/circuits/poseidon.circom";


template TransactionValidation() {

    signal input sender_balance_before;
    signal input transfer_amount;
    signal input fee;
    signal input sender_balance_after;

    signal output valid;


    signal computed_after;

    computed_after <== sender_balance_before
                    - transfer_amount
                    - fee;

    sender_balance_after === computed_after;


    valid <== 1;
}


component main = TransactionValidation();


pragma circom 2.0.0;

include "../node_modules/circomlib/circuits/poseidon.circom";

template TrustVerification() {

    // -----------------------------
    // INPUTS
    // -----------------------------
    signal input vehicle_private_id;
    signal input nonce;
    signal input pos_x;
    signal input pos_y;
    signal input speed;

    signal input identity_commitment;
    signal input mobility_commitment;

    // -----------------------------
    // IDENTITY COMMITMENT (POSEIDON)
    // -----------------------------
    component id_hash = Poseidon(2);
    id_hash.inputs[0] <== vehicle_private_id;
    id_hash.inputs[1] <== nonce;

    identity_commitment === id_hash.out;

    // -----------------------------
    // MOBILITY COMMITMENT (POSEIDON)
    // -----------------------------
    component mobility_hash = Poseidon(3);
    mobility_hash.inputs[0] <== pos_x;
    mobility_hash.inputs[1] <== pos_y;
    mobility_hash.inputs[2] <== speed;

    mobility_commitment === mobility_hash.out;
}


// -----------------------------
// MAIN COMPONENT
// -----------------------------
component main {public [identity_commitment, mobility_commitment]} = TrustVerification();

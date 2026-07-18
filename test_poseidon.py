from vanet_module.circuit_io import poseidon_hash

vehicle_id = 123
nonce = 456

print(
    poseidon_hash(
        [
            vehicle_id,
            nonce
        ]
    )
)

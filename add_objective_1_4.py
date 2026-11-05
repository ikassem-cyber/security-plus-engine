
from pathlib import Path
import json

OBJECTIVES_FILE = Path(
    "src/security_plus_engine/data/sy0_701_objectives.json"
)

concept_data = [
    # Public Key Infrastructure (PKI)
    ("Public key", "PKI",
     ["asymmetric cryptography", "public key distribution", "encryption", "signature verification"]),
    ("Private key", "PKI",
     ["secret key", "private key protection", "decryption", "digital signing"]),
    ("Key escrow", "PKI",
     ["escrow agent", "key recovery", "third-party custody", "recovery authorization"]),

    # Encryption
    ("Full-disk encryption", "Encryption",
     ["FDE", "whole disk encryption", "data at rest", "BitLocker"]),
    ("Partition encryption", "Encryption",
     ["volume encryption", "encrypted partition", "storage segmentation"]),
    ("File encryption", "Encryption",
     ["file-level encryption", "EFS", "individual file protection"]),
    ("Volume encryption", "Encryption",
     ["logical volume", "encrypted volume", "storage protection"]),
    ("Database encryption", "Encryption",
     ["TDE", "database-at-rest encryption", "database encryption keys"]),
    ("Record encryption", "Encryption",
     ["record-level encryption", "field-level encryption", "granular data protection"]),
    ("Transport encryption", "Encryption",
     ["TLS", "data in transit", "HTTPS", "secure communication"]),
    ("Symmetric encryption", "Encryption",
     ["shared secret", "AES", "block cipher", "stream cipher"]),
    ("Asymmetric encryption", "Encryption",
     ["public-private key pair", "RSA", "ECC", "hybrid encryption"]),
    ("Key exchange", "Encryption",
     ["Diffie-Hellman", "ECDHE", "shared secret establishment", "forward secrecy"]),
    ("Encryption algorithms", "Encryption",
     ["AES", "RSA", "ECC", "cryptographic algorithm selection"]),
    ("Key length", "Encryption",
     ["key size", "brute-force resistance", "security strength", "performance tradeoff"]),

    # Cryptographic tools
    ("Trusted Platform Module", "Cryptographic tools",
     ["TPM", "hardware-backed keys", "measured boot", "disk encryption key protection"]),
    ("Hardware Security Module", "Cryptographic tools",
     ["HSM", "hardware key storage", "cryptographic operations", "tamper resistance"]),
    ("Key management system", "Cryptographic tools",
     ["KMS", "key rotation", "key lifecycle", "key access control"]),
    ("Secure enclave", "Cryptographic tools",
     ["isolated execution", "protected key storage", "hardware security boundary"]),

    # Obfuscation
    ("Steganography", "Obfuscation",
     ["hidden messages", "image steganography", "concealment", "covert communication"]),
    ("Tokenization", "Obfuscation",
     ["token vault", "surrogate value", "payment data protection", "data substitution"]),
    ("Data masking", "Obfuscation",
     ["redaction", "dynamic masking", "static masking", "sensitive data concealment"]),

    # Hashing
    ("Hashing", "Hashing",
     ["one-way function", "SHA-256", "integrity", "digest", "collision resistance"]),
    ("Salting", "Hashing",
     ["unique salt", "password hashes", "rainbow table resistance", "salt storage"]),

    # Digital signatures
    ("Digital signatures", "Digital signatures",
     ["signing", "signature verification", "authenticity", "integrity", "non-repudiation"]),

    # Key stretching
    ("Key stretching", "Key stretching",
     ["PBKDF2", "bcrypt", "scrypt", "Argon2", "work factor"]),

    # Blockchain
    ("Blockchain", "Blockchain",
     ["hash-linked blocks", "distributed ledger", "tamper evidence", "consensus"]),
    ("Open public ledger", "Blockchain",
     ["public ledger", "transparent transactions", "distributed recordkeeping"]),

    # Certificates
    ("Certificate authorities", "Certificates",
     ["CA", "certificate issuance", "certificate signing", "trust hierarchy"]),
    ("Certificate revocation lists", "Certificates",
     ["CRL", "revoked certificates", "revocation checking"]),
    ("Online Certificate Status Protocol", "Certificates",
     ["OCSP", "certificate status", "revocation response"]),
    ("Self-signed certificates", "Certificates",
     ["self-signed", "internal trust", "certificate validation warning"]),
    ("Third-party certificates", "Certificates",
     ["publicly trusted CA", "third-party validation", "trusted certificates"]),
    ("Root of trust", "Certificates",
     ["trust anchor", "root CA", "certificate chain", "chain validation"]),
    ("Certificate signing request", "Certificates",
     ["CSR", "public key submission", "subject information", "certificate request"]),
    ("Wildcard certificates", "Certificates",
     ["wildcard", "subdomain coverage", "certificate scope"]),

    # Additional certificate concepts
    ("Certificate chain", "Certificates",
     ["intermediate CA", "root CA", "chain of trust", "path validation"]),
    ("Certificate expiration and renewal", "Certificates",
     ["validity period", "renewal", "expired certificate", "certificate lifecycle"]),
    ("Certificate pinning", "Certificates",
     ["pinned public key", "certificate validation", "trust restriction"]),
]

concepts = [
    {
        "concept_id": f"1.4-C{i:02d}",
        "name": name,
        "category": category,
        "keywords": keywords,
        "related_concepts": [],
        "question_types": ["MCQ", "scenario", "PBQ"],
    }
    for i, (name, category, keywords)
    in enumerate(concept_data, start=1)
]


def add_objective_concepts():
    data = json.loads(
        OBJECTIVES_FILE.read_text(encoding="utf-8")
    )

    for domain in data["domains"]:
        for objective in domain["objectives"]:
            if objective["id"] != "1.4":
                continue

            existing_ids = {
                concept["concept_id"]
                for concept in objective["concepts"]
            }

            new_concepts = [
                concept
                for concept in concepts
                if concept["concept_id"] not in existing_ids
            ]

            if not new_concepts:
                print(
                    "Objective 1.4 already contains all "
                    "39 concepts."
                )
                return

            objective["concepts"].extend(new_concepts)

            OBJECTIVES_FILE.write_text(
                json.dumps(data, indent=2) + "\n",
                encoding="utf-8",
            )

            print(
                f"Added {len(new_concepts)} concepts "
                "to Objective 1.4."
            )
            return

    raise ValueError("Objective 1.4 was not found.")


if __name__ == "__main__":
    add_objective_concepts()

"""
Password hashing service (Bcrypt).

Why hashing instead of plaintext?
---------------------------------
Storing plaintext passwords is unacceptable: a single database breach would
expose every user's credentials. A *cryptographic hash* is a one-way function
- given the hash it is computationally infeasible to recover the password.

Why Bcrypt specifically?
------------------------
Plain hashes (MD5, SHA-256) are too fast: an attacker with a GPU can compute
billions of hashes per second and brute-force common passwords. Bcrypt is a
*deliberately slow*, *adaptive* algorithm:

    * It applies a per-password random **salt**, defeating rainbow tables
      and ensuring two users with the same password produce different hashes.
    * Its **cost factor** (log rounds) can be increased over time to keep
      pace with hardware improvements.
    * It is battle-tested and recommended by OWASP for password storage.

This module exposes a thin, audit-friendly wrapper around Flask-Bcrypt so
that the rest of the codebase never touches raw hashing primitives.
"""

from flask_bcrypt import Bcrypt

# Single Flask-Bcrypt instance, bound to the application inside the
# application factory via ``bcrypt.init_app(app)``.
bcrypt = Bcrypt()


class PasswordHasher:
    """Stateless façade over Flask-Bcrypt for password storage."""

    @staticmethod
    def hash(plaintext_password: str) -> str:
        """
        Generate a salted Bcrypt hash for the given plaintext password.

        The returned string already embeds the algorithm identifier, the
        cost factor and the random 16-byte salt, so it can be stored as a
        single column in the database.

        Example output:
            $2b$12$E1xQ9...<22-char salt><31-char hash>
        """
        if not isinstance(plaintext_password, str) or not plaintext_password:
            raise ValueError("Password must be a non-empty string.")

        # ``generate_password_hash`` returns bytes; decode to UTF-8 so the
        # value can be stored as a regular VARCHAR/Text column.
        return bcrypt.generate_password_hash(plaintext_password).decode("utf-8")

    @staticmethod
    def verify(stored_hash: str, candidate_password: str) -> bool:
        """
        Verify a candidate password against a previously stored Bcrypt hash.

        Bcrypt internally extracts the salt and cost factor from the stored
        hash and recomputes the digest in constant time, mitigating timing
        side-channel attacks.
        """
        if not stored_hash or not candidate_password:
            return False
        try:
            return bcrypt.check_password_hash(stored_hash, candidate_password)
        except (ValueError, TypeError):
            # Malformed hash in the database -> fail closed.
            return False

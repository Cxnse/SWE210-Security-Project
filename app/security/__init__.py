"""
Security package.

This package isolates every security-critical primitive used by the
application so that it can be reviewed and reasoned about in isolation:

    * hashing.py     -> Bcrypt password hashing & verification
    * encryption.py  -> AES-GCM symmetric encryption for sensitive PII
    * rbac.py        -> Role-Based Access Control decorators

Keeping these concerns in dedicated modules satisfies the SWE210 reporting
requirement of "well-commented and isolated" security code.
"""

# Security Requirements (SWE210 Guidelines)

The items in this document will be proven in the project report (5-8 pages PDF). Therefore, these sections should be especially emphasized, well-commented (in English), and isolated when writing the code.

## 1. Authentication Implementation
* A custom Login and Register system must be coded.
* No passwords will be stored as plaintext in the database.
* Passwords must be salted and hashed using **Bcrypt** or **Argon2** algorithms.

## 2. Access Control / RBAC
* The system has two distinct roles: `Admin` and `User`.
* `Admin`: Manages facilities, adds events/sessions, views all reservations.
* `User`: Can only make and cancel their own reservations.
* **Critical:** Unauthorized access must be prevented. If a `User` manually tries to access an endpoint like `/admin/add_event` via the URL, the backend must detect this and return a `403 Unauthorized` error or a custom error page.

## 3. Encryption Implementation
* Sensitive data defined in the system (e.g., User's phone number, National ID, or private notes) will not be written directly to the database.
* This data will be encrypted (Encryption) using the **AES (Advanced Encryption Standard)** algorithm and stored securely.
* When the user (or authorized Admin) logs into the dashboard, this encrypted data will be decrypted in the background (Decryption) and reflected as plain text on the interface.
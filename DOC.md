# Unified Authentication & Passkey Module - Architectural Specification & Function Handbook

This documentation provides a comprehensive architectural overview, code-level explanation, and step-by-step sequence diagrams of the **Unified Authentication & Passkey Module**.

---

## Table of Contents
- [1. System Architecture Diagram](#1-system-architecture-diagram)
- [2. Backend Functions Walkthrough](#2-backend-functions-walkthrough)
  - [2.A Database & Model Declarations](#2a-database--model-declarations)
  - [2.B Core Authentication, JWT, and Security Helpers](#2b-core-authentication-jwt-and-security-helpers-authpy)
  - [2.C Email Recovery Dispatcher](#2c-email-recovery-dispatcher-email_servicepy)
  - [2.D API Endpoints Routing Logic](#2d-api-endpoints-routing-logic)
- [3. Frontend Functions Walkthrough](#3-frontend-functions-walkthrough)
  - [3.A Session Management Store](#3a-session-management-store-storeauthjs)
  - [3.B WebAuthn ArrayBuffer Translation Helpers](#3b-webauthn-arraybuffer-translation-helpers-utilswebauthnjs)
  - [3.C Login View Operations](#3c-login-view-operations-loginvue)
  - [3.D Dashboard Operations](#3d-dashboard-operations-dashboardvue)
This document serves as the developer manual and function specification guide for the **Unified Authentication & Passkey Module**. It details the exact operational flow, parameters, logic, and internal code mechanics of every core function across the system.


## 1. System Architecture Diagram

```mermaid
graph TD
    subgraph Frontend Vue 3 SPA
        A[App.vue Layout]
        B[views/Login.vue]
        C[views/Dashboard.vue]
        D[store/auth.js Session Store]
        E[utils/webauthn.js Buffer Translators]
    end

    subgraph Backend FastAPI
        F[app.py API Registry]
        G[auth.py Guards & JWT]
        H[passkey.py WebAuthn Options]
        I[oauth.py Third Party Logins]
        J[admin.py Account Controls]
        K[email_service.py SMTP Dispatcher]
    end

    subgraph Database
        L[(PostgreSQL / SQLite fallback)]
    end

    B <-->|HTTP POST JSON| F
    C <-->|Biometric Handshakes / Admin JSON| F
    F <-->|Query / Commit Session| L
    G <-->|Bcrypt Verify| F
    H <-->|Duo WebAuthn Core| F
    I <-->|httpx Request exchange| OAuthServer[Google & GitHub OAuth Server]
    K <-->|smtplib connection| MailServer[Gmail/SMTP Server]
```

---

## 2. Backend Functions Walkthrough

### 2.A Database & Model Declarations

#### 1. `get_db()` in [database.py](./database.py)
*   **How it works**: A generator function declared as a FastAPI dependency. It opens a database session, yields control to the request endpoint handler, and guarantees the session is closed when the request lifecycle terminates.
*   **Operational Flow**:
    1. Instantiates `db = SessionLocal()`.
    2. `yield db` passes the transaction session to the active route.
    3. The `finally:` block executes `db.close()`, releasing the connection back to the connection pool.

#### 2. Models in [models.py](./models.py)
*   `User`: Represents database credentials. Linked to `PasskeyCredential` and `OAuthAccount` via cascade relationships.
*   `PasskeyCredential`: Stores public keys. Linked to `User` via foreign key relationship.
*   `OAuthAccount`: Connects user logins to Google and GitHub authentication IDs.

---

### 2.B Core Authentication, JWT, and Security Helpers ([auth.py](./auth.py))

#### 1. `get_password_hash(password: str) -> str`
*   **How it works**: Uses `passlib` context to generate a secure salted bcrypt hash from a raw password string.
*   **Code logic**:
    ```python
    return pwd_context.hash(password)
    ```

#### 2. `verify_password(plain_password: str, hashed_password: str) -> bool`
*   **How it works**: Verifies a plain text password against a saved bcrypt hash. Returns `False` if no hash is stored (as is the case for passwordless OAuth-only users).
*   **Code logic**:
    ```python
    if not hashed_password:
        return False
    return pwd_context.verify(plain_password, hashed_password)
    ```

#### 3. `create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str`
*   **How it works**: Encodes a user payload into a JWT token using the HS256 signing algorithm.
*   **Operational Flow**:
    1. Copies the payload dictionary.
    2. Calculates token expiration based on `ACCESS_TOKEN_EXPIRE_MINUTES` (defaults to 24 hours).
    3. Appends the expiration timestamp `exp` key to the payload data.
    4. Invokes `jwt.encode()` using `SECRET_KEY` and returns the signature-verified JWT token.

#### 4. `create_password_reset_token() -> tuple[str, datetime]`
*   **How it works**: Generates a secure, random recovery token for forgotten password requests.
*   **Code logic**:
    ```python
    token = secrets.token_urlsafe(32)
    expires = datetime.utcnow() + timedelta(minutes=15)
    return token, expires
    ```

#### 5. `get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User`
*   **How it works**: Extraction guard dependency. Extracts JWT payloads from HTTP Authorization headers and validates authorization constraints.
*   **Operational Flow**:
    1. Intercepts bearer token string. Throws `401 Unauthorized` if empty.
    2. Runs `jwt.decode()` using the server's `SECRET_KEY` (HS256).
    3. Extracts `sub` (user email) and `user_id`. Throws `401 Unauthorized` if signature is broken or fields are missing.
    4. Queries the user record: `db.query(User).filter(User.id == token_id).first()`.
    5. Checks the user's status. If set to `suspended`, blocks the request and throws a `403 Forbidden` exception.
    6. Returns the validated `User` database object to the endpoint.

#### 6. `get_current_admin(current_user: User = Depends(get_current_user)) -> User`
*   **How it works**: Role check dependency. Restricts endpoint access to administrators.
*   **Code logic**:
    ```python
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access forbidden: Administrator privileges required")
    return current_user
    ```

---

### 2.C Email Recovery Dispatcher ([email_service.py](./email_service.py))

#### 1. `send_reset_password_email(to_email: str, token: str, origin: str) -> bool`
*   **How it works**: Sends a styled HTML password recovery email to the recipient using Python's standard `smtplib`. Falls back to console output if SMTP credentials are not configured in the environment.
*   **Operational Flow**:
    1. Checks if `SMTP_HOST`, `SMTP_USERNAME`, and `SMTP_PASSWORD` are configured. If missing, prints the recovery link to the console terminal and returns `False`.
    2. Builds a multipart email message (`MIMEMultipart('alternative')`) mapping header details (Subject, To, From).
    3. Generates a fallback plain-text version alongside a styled, containerized HTML template hosting the recovery link.
    4. Connects to the SMTP server: `server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)`.
    5. Upgrades connection to secure TLS: `server.starttls()`.
    6. Authenticates using `server.login(username, password)`.
    7. Dispatches the email and closes the connection.

---

### 2.D API Endpoints Routing Logic

#### 1. Traditional Auth APIs in [app.py](./app.py)

*   **`register`** (`POST /api/auth/register`):
    1. Validates whether the requested email already exists in the database.
    2. Counts existing users. If the database is empty, assigns the `admin` role to the account. Otherwise, assigns the `user` role.
    3. Generates a password hash using [get_password_hash](./auth.py) and saves the user record to the database.

*   **`login`** (`POST /api/auth/login`):
    1. Queries the user table using the request email.
    2. Compares the request password against the hashed password using [verify_password](./auth.py).
    3. Verifies account status. Throws `403 Forbidden` if the account has been suspended by an administrator.
    4. Generates a signed JWT token using [create_access_token](./auth.py) and returns it alongside the user profile object.

*   **`forgot_password`** (`POST /api/auth/forgot-password`):
    1. Queries the user by email. If not found, returns success to prevent email verification probing.
    2. Generates a secure recovery token and expiration window using [create_password_reset_token](./auth.py).
    3. Saves the token and expiration to the user record in the database.
    4. Resolves the request origin header and calls `send_reset_password_email()`.

*   **`reset_password`** (`POST /api/auth/reset-password`):
    1. Queries the user table for records matching the request token where `reset_token_expires` is in the future.
    2. Throws `400 Bad Request` if the token is invalid or expired.
    3. Hashes the new password, updates the user record, clears the reset fields, and commits the changes.

---

#### 2. Passkey / WebAuthn APIs in [passkey.py](./passkey.py)

*   **`register_options`** (`POST /api/passkey/register/options`):
    1. Loads the authenticated user using `Depends(get_current_user)`.
    2. Converts the user ID to bytes.
    3. Iterates over the user's existing credentials and builds an exclusion list to prevent duplicate registrations.
    4. Calls the library's `generate_registration_options` using your configured `RP_ID` and `RP_NAME`.
    5. Saves the generated challenge in the `pending_reg_challenges` memory dictionary and returns the JSON configuration options.

*   **`register_verify`** (`POST /api/passkey/register/verify`):
    1. Verifies the request email exists in the `pending_reg_challenges` memory dictionary.
    2. Retrieves the expected challenge and original request origin from the headers.
    3. Invokes `verify_registration_response` using the client's credential response.
    4. Encodes the resulting public key and credential ID to Base64URL format.
    5. Saves a new `PasskeyCredential` database record linked to the user.

*   **`login_options`** (`POST /api/passkey/login/options`):
    1. Queries the user by email. Throws `404 Not Found` if the user does not exist or is suspended.
    2. Maps the user's registered keys to a list of allowed credential descriptors.
    3. Calls `generate_authentication_options` using the Relying Party ID.
    4. Saves the challenge in the `pending_auth_challenges` memory dictionary and returns the options.

*   **`login_verify`** (`POST /api/passkey/login/verify`):
    1. Retrieves the challenge from `pending_auth_challenges` using the email.
    2. Loads the user record and fetches the matching credential from the database using the credential ID.
    3. Decodes the stored public key to raw bytes.
    4. Calls `verify_authentication_response`, verifying the challenge, origin, signature, and that the signature counter is greater than the stored value.
    5. Updates the database signature count to prevent replay attacks.
    6. Generates a signed JWT token and returns it alongside the user profile object.

---

#### 3. Social OAuth Login APIs in [oauth.py](./oauth.py)

*   **`oauth_login`** (`POST /api/auth/oauth`):
    1. Validates the request provider (`google` or `github`).
    2. Calls `exchange_google_code` or `exchange_github_code` depending on the provider.
    3. **Token Exchange Phase**:
        *   If credentials are missing or the code is mocked, returns sandbox profiles.
        *   Otherwise, sends a POST request with the authorization code to the provider's token exchange endpoint.
        *   Sends a GET request to the provider's user profile endpoint using the retrieved access token.
        *   Fetches the user's verified email and name.
    4. Queries the user table by email. If the user does not exist, registers a new user (assigns the `admin` role if the database is empty).
    5. Links the provider ID to the user ID in the `oauth_accounts` table.
    6. Generates a signed JWT token and returns it to the client.

---

#### 4. Administrative Account Controls in [admin.py](./admin.py)

*   **`update_user`** (`PUT /api/admin/users/{user_id}`):
    1. Checks if the target user exists.
    2. If the admin is modifying their own account, prevents self-suspension or self-privilege demotions.
    3. Updates user fields (name, role, status) and commits the changes.

*   **`delete_user`** (`DELETE /api/admin/users/{user_id}`):
    1. Checks if the target user exists.
    2. Prevents the administrator from deleting their own account.
    3. Removes the user record from the database (associated credentials are automatically removed via database cascades) and commits the changes.

---

## 3. Frontend Functions Walkthrough

### 3.A Session Management Store ([store/auth.js](./frontend/src/store/auth.js))

#### 1. `setToken(token: str)`
*   **How it works**: Updates the reactive token state and saves it to local storage.
*   **Code logic**:
    ```javascript
    this.token = token
    if (token) localStorage.setItem('token', token)
    else localStorage.removeItem('token')
    ```

#### 2. `setUser(user: dict)`
*   **How it works**: Updates the user profile state and saves a serialized copy to local storage.
*   **Code logic**:
    ```javascript
    this.user = user
    if (user) localStorage.setItem('user', JSON.stringify(user))
    else localStorage.removeItem('user')
    ```

#### 3. `logout()`
*   **How it works**: Resets the active session and clears the browser storage.
*   **Code logic**:
    ```javascript
    this.setToken(null)
    this.setUser(null)
    ```

---

### 3.B WebAuthn ArrayBuffer Translation Helpers ([utils/webauthn.js](./frontend/src/utils/webauthn.js))

#### 1. `bufferToBase64url(buffer: ArrayBuffer) -> str`
*   **How it works**: Converts a raw binary array buffer returned by browser APIs into a URL-safe Base64 string for API payloads.
*   **Operational Flow**:
    1. Instantiates a `Uint8Array` wrapper over the buffer.
    2. Converts the binary values to characters: `String.fromCharCode()`.
    3. Converts the binary string to Base64 using `btoa()`.
    4. Strips padding characters (`=`) and replaces URL-unsafe symbols (`+` to `-`, `/` to `_`).

#### 2. `base64urlToBuffer(base64url: str) -> ArrayBuffer`
*   **How it works**: Reconstructs binary arrays from URL-safe Base64 strings.
*   **Operational Flow**:
    1. Replaces URL-safe characters with base64 symbols (`-` to `+`, `_` to `/`).
    2. Appends missing padding characters (`=`).
    3. Decodes the Base64 string using `atob()`.
    4. Writes character byte values into a new `Uint8Array` byte buffer.

#### 3. `prepareRegistrationOptions(options: dict) -> dict`
*   **How it works**: Prepares registration options received from the server by converting Base64 strings back to binary buffers before calling `navigator.credentials.create()`.
*   **Code logic**:
    ```javascript
    const copy = JSON.parse(JSON.stringify(options));
    copy.challenge = base64urlToBuffer(copy.challenge);
    copy.user.id = base64urlToBuffer(copy.user.id);
    if (copy.excludeCredentials) {
      copy.excludeCredentials = copy.excludeCredentials.map(cred => ({
        ...cred,
        id: base64urlToBuffer(cred.id)
      }));
    }
    return copy;
    ```

#### 4. `serializeRegistrationCredential(credential: Credential) -> dict`
*   **How it works**: Serializes binary authenticator fields to Base64URL text fields before sending the payload to `/api/passkey/register/verify`.
*   **Code logic**:
    ```javascript
    return {
      id: credential.id,
      rawId: bufferToBase64url(credential.rawId),
      type: credential.type,
      response: {
        clientDataJSON: bufferToBase64url(credential.response.clientDataJSON),
        attestationObject: bufferToBase64url(credential.response.attestationObject),
        transports: credential.response.getTransports ? credential.response.getTransports() : []
      }
    };
    ```

#### 5. `prepareAuthenticationOptions(options: dict) -> dict`
*   **How it works**: Pre-processes authentication options before calling `navigator.credentials.get()`.
*   **Code logic**:
    ```javascript
    const copy = JSON.parse(JSON.stringify(options));
    copy.challenge = base64urlToBuffer(copy.challenge);
    if (copy.allowCredentials) {
      copy.allowCredentials = copy.allowCredentials.map(cred => ({
        ...cred,
        id: base64urlToBuffer(cred.id)
      }));
    }
    return copy;
    ```

#### 6. `serializeAuthenticationCredential(credential: Credential) -> dict`
*   **How it works**: Serializes assert details returned by the browser API into a JSON payload for verification.
*   **Code logic**:
    ```javascript
    return {
      id: credential.id,
      rawId: bufferToBase64url(credential.rawId),
      type: credential.type,
      response: {
        clientDataJSON: bufferToBase64url(credential.response.clientDataJSON),
        authenticatorData: bufferToBase64url(credential.response.authenticatorData),
        signature: bufferToBase64url(credential.response.signature),
        userHandle: credential.response.userHandle ? bufferToBase64url(credential.response.userHandle) : null
      }
    };
    ```

---

### 3.C Login View Operations ([Login.vue](./frontend/src/views/Login.vue))

#### 1. `handleLogin()`
*   **How it works**: Submits traditional email and password values to the login API. On success, updates the session store and redirects the user to the dashboard.

#### 2. `handlePasskeyLogin()`
*   **How it works**: Orchestrates the passkey login flow:
    1. Fetches challenge options using `POST /api/passkey/login/options`.
    2. Formats options using `prepareAuthenticationOptions()`.
    3. Calls the browser API: `navigator.credentials.get({ publicKey })`.
    4. Packages the credential signature using `serializeAuthenticationCredential()`.
    5. Calls `POST /api/passkey/login/verify` and updates the session store on success.

#### 3. `handleOAuthLogin(provider: str)`
*   **How it works**: Initiates the OAuth flow:
    1. Requests configurations using `/api/auth/oauth/config`.
    2. If a Client ID is configured, redirects the browser to the provider's authorization portal.
    3. If no Client ID is configured, falls back to mock registration and sign-in.

---

### 3.D Dashboard Operations ([Dashboard.vue](./frontend/src/views/Dashboard.vue))

#### 1. `registerPasskey()`
*   **How it works**: Registers a new passkey:
    1. Requests registration challenges using `POST /api/passkey/register/options`.
    2. Decodes options using `prepareRegistrationOptions()`.
    3. Calls the browser API: `navigator.credentials.create({ publicKey })`.
    4. Packages the response using `serializeRegistrationCredential()`.
    5. Calls `POST /api/passkey/register/verify` to register the new key in the database.

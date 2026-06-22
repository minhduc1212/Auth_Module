# Unified Authentication & Passkey Module

A secure, modular, and developer-friendly full-stack authentication system built with **FastAPI** (Python 3.11+) and **Vue.js 3** (Vite + Tailwind CSS v4). It features traditional credentials, WebAuthn Passkeys, social OAuth2 (Google & GitHub), and an administrative user management dashboard.

---

## Table of Contents
- [Features](#features)
- [File Structure](#file-structure)
- [Installation & Setup](#installation--setup)
  - [1. Backend Setup](#1-backend-setup)
  - [2. Frontend Setup](#2-frontend-setup)
- [How to Use the System & Add Credentials](#how-to-use-the-system--add-credentials)
  - [A. First-Time Registration & Admin Setup](#a-first-time-registration--admin-setup)
  - [B. Registering a Passkey (Touch ID, Face ID, or Security Key)](#b-registering-a-passkey-touch-id-face-id-or-security-key)
  - [C. Adding Real Google & GitHub OAuth Credentials](#c-adding-real-google--github-oauth-credentials)
- [How to Integrate this Module into Other Projects](#how-to-integrate-this-module-into-other-projects)
  - [1. Backend Integration](#1-backend-integration)
  - [2. Frontend Integration](#2-frontend-integration)

---

## Features

1.  **Traditional Authentication**: Full register, login, profile check, and session validation flows using JWT tokens.
2.  **WebAuthn Passkeys**: Passwordless logins utilizing native biometric credentials (Face ID, Touch ID, Windows Hello) or physical YubiKeys.
3.  **Third-Party OAuth2**: Authenticate via Google and GitHub. Features a local Mock mode that lets developers test callbacks and redirects instantly without registering client IDs.
4.  **Admin Console**: Fully integrated account panel where administrators can search user lists, toggle user roles (User vs. Admin), suspend/activate accounts, and delete records.
5.  **Simulated Email Reset**: Handles forgotten password loops by logging cryptographic tokens directly to stdout and presenting a development bypass link for easy testing.
6.  **Resilient Persistence**: Connects to PostgreSQL (configured by default to port `1704`) and transparently falls back to SQLite (`auth_module.db`) if the database is unreachable.

---

## File Structure

```text
├── database.py         # DB connection setup (PostgreSQL with SQLite fallback)
├── models.py           # SQLAlchemy tables schema (User, Passkeys, OAuth)
├── schemas.py          # Pydantic validation request/response models
├── auth.py             # JWT handling, hashing, and access dependencies
├── passkey.py          # WebAuthn options and response verification API
├── oauth.py            # Google/GitHub callback handlers (with Demo Mock Mode)
├── admin.py            # Account control and list APIs (Admin restricted)
├── app.py              # Main FastAPI app, routes, and SPA static hosting
├── requirements.txt    # Python backend package dependencies
└── frontend/           # Vue 3 SPA frontend codebase
    ├── dist/           # Compiled static output served by FastAPI
    ├── src/
    │   ├── App.vue     # Page skeleton and toast notifications
    │   ├── router.js   # Client routes and guard controls
    │   ├── main.js     # App bootstrap entry
    │   ├── store/      # Reactive auth states
    │   ├── utils/      # Toast dispatchers and WebAuthn buffer converters
    │   └── views/      # Sign-in, register, reset password, and dashboard pages
    └── vite.config.js  # Vite settings, Tailwind v4 compiler, & port 8000 proxy
```

---

## Installation & Setup

### Prerequisites
*   Python 3.11+
*   Node.js v24+ (and npm v11+)
*   PostgreSQL (Default port: `1704`, Database: `auth_module`, Username: `postgres`)

### 1. Backend Setup

1.  Create and activate your virtual environment:
    ```bash
    python -m venv .venv
    # Windows
    .venv\Scripts\activate
    # macOS/Linux
    source .venv/bin/activate
    ```
2.  Install backend dependencies:
    ```bash
    pip install -r requirements.txt
    ```
3.  Create a `.env` file in the root directory (optional, standard defaults are pre-configured):
    ```env
    DATABASE_URL=postgresql://postgres:postgres@localhost:1704/auth_module
    SECRET_KEY=your-custom-jwt-secret-key-string-here
    ACCESS_TOKEN_EXPIRE_MINUTES=1440
    
    # OAuth configuration (optional)
    GOOGLE_CLIENT_ID=your-google-client-id
    GOOGLE_CLIENT_SECRET=your-google-client-secret
    GITHUB_CLIENT_ID=your-github-client-id
    GITHUB_CLIENT_SECRET=your-github-client-secret

    # SMTP Mail server configuration (optional)
    SMTP_HOST=smtp.gmail.com
    SMTP_PORT=587
    SMTP_USERNAME=your-email@gmail.com
    SMTP_PASSWORD=your-gmail-app-password
    SMTP_FROM=your-email@gmail.com
    ```
4.  Launch the FastAPI server:
    ```bash
    python -m uvicorn app:app --port 8000
    ```

### 2. Frontend Setup

1.  Navigate to the `frontend/` directory:
    ```bash
    cd frontend
    ```
2.  Install packages:
    ```bash
    npm install
    ```
3.  Choose your running mode:
    *   **Development Mode** (Hot-reloads, proxies API to backend port 8000):
        ```bash
        npm run dev
        ```
        Access the dev UI at `http://localhost:5173`.
    *   **Production Build** (Compiles assets into static files served directly by FastAPI):
        ```bash
        npm run build
        ```
        Access the integrated application directly at the backend host: `http://localhost:8000`.

---

## How to Use the System & Add Credentials

### A. First-Time Registration & Admin Setup
1.  Navigate to `http://localhost:8000/register`.
2.  Fill in your details and click **Register Account**.
3.  *Note: The first user registered on the database automatically receives the **Admin** role, giving you full access to the Admin Dashboard to manage users, suspend accounts, and delete members.*

### B. Registering a Passkey (Touch ID, Face ID, or Security Key)
Passkeys allow secure, passwordless cryptographic logins.
1.  Sign in to the application and navigate to the **Dashboard**.
2.  Under the **Passwordless Keys** card, click **Register New Passkey**.
3.  Your browser will prompt you to set up a passkey using your device's biometrics scanner (Face ID, Touch ID, Windows Hello) or a USB security token (like a YubiKey).
4.  Once scanned, the key is linked to your account.
5.  **Logging In**: On the login page (`http://localhost:8000/login`), simply input your email and click **Sign In with Passkey (Touch ID / Face ID)**. You can now log in securely without entering your password!

### C. Adding Real Google & GitHub OAuth Credentials
By default, social login buttons operate in a mock simulation mode for testing. To configure real social sign-ins:
1.  **Google**:
    *   Go to the [Google Cloud Console](https://console.cloud.google.com/).
    *   Create a project and go to **APIs & Services > Credentials**.
    *   Configure the **OAuth consent screen** and create **OAuth 2.0 Client IDs**.
    *   Set the **Authorized redirect URIs** to `http://localhost:8000/login` (or `http://localhost:5173/login` for dev mode).
    *   Copy the Client ID and Secret to your `.env` file.
2.  **GitHub**:
    *   Go to **GitHub Settings > Developer Settings > OAuth Apps**.
    *   Click **Register a new application**.
    *   Set the **Authorization callback URL** to `http://localhost:8000/login` (or `http://localhost:5173/login`).
    *   Generate a new Client Secret.
    *   Copy the Client ID and Secret to your `.env` file.

---

## How to Integrate this Module into Other Projects

This module is designed to be self-contained so you can easily integrate it into any existing Python/FastAPI backend and JavaScript/Vue.js frontend.

### 1. Backend Integration

1.  **Copy the Files**: Copy the following python modules into your target project's backend directory:
    *   `database.py` (database configuration & fallbacks)
    *   `models.py` (SQL schemas)
    *   `schemas.py` (request validation schemas)
    *   `auth.py` (JWT and password verification)
    *   `passkey.py` (WebAuthn routes)
    *   `oauth.py` (Social login routes)
    *   `admin.py` (User administration endpoints)
2.  **Mount the API Routers**: Import and include the routers in your main FastAPI entry file (e.g. `main.py`):
    ```python
    from fastapi import FastAPI
    import passkey
    import admin
    import oauth
    
    app = FastAPI()
    
    app.include_router(oauth.router)
    app.include_router(passkey.router)
    app.include_router(admin.router)
    ```
3.  **Run Database Migrations**: Import the models into your metadata setup (or Alembic migrations environment) and create the tables:
    ```python
    from database import engine, Base
    import models
    
    # Automatically creates users, passkey_credentials, and oauth_accounts tables
    Base.metadata.create_all(bind=engine)
    ```

### 2. Frontend Integration

1.  **Copy the Code**:
    *   Copy the state store [store/auth.js](./frontend/src/store/auth.js) to manage active login tokens.
    *   Copy the WebAuthn buffer translation utilities [utils/webauthn.js](./frontend/src/utils/webauthn.js).
    *   Copy the login, registration, recovery, and dashboard page views from `views/` into your pages folder.
2.  **Register Frontend Routes**: Add the paths to your router mapping (e.g., `router/index.js` or `router.js`):
    ```javascript
    import Login from './views/Login.vue'
    import Dashboard from './views/Dashboard.vue'
    
    const routes = [
      { path: '/login', component: Login, meta: { guestOnly: true } },
      { path: '/dashboard', component: Dashboard, meta: { requiresAuth: true } }
    ]
    ```
3.  **Update Routing Guards**: Integrate the navigation checks to block access to your app's main pages if no JWT token is stored:
    ```javascript
    router.beforeEach((to, from, next) => {
      const token = localStorage.getItem('token')
      if (to.meta.requiresAuth && !token) {
        next('/login')
      } else {
        next()
      }
    })
    ```

# AquaPlan System Architecture

Frontend: React + TypeScript + Vite.
Backend: Python + FastAPI.
Database: SQLite.
Deployment: Local Web Application.
Interface: Arabic + English.
Architecture: Modular Monolith.

Frontend communicates with backend using local HTTP JSON APIs.
Backend serves the production frontend build.
Default host: 127.0.0.1.
Default port: 8000.
Runtime must not require internet connectivity.

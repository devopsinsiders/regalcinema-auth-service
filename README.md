# 🔐 RegalCinema Auth Service

Authentication and identity microservice for the **RegalCinema** 🎬 vintage singleplex platform. Built with **FastAPI** and **PostgreSQL**, providing JWT-based user registration, login, and profile verification.

## 🏗️ Architecture & Responsibilities

- 📝 User registration with password hashing and PostgreSQL persistence (`auth` schema)
- 🔑 JWT access token issuance and verification (`HS256`)
- 👤 Authenticated user profile retrieval
- 🩺 Healthcheck endpoint for container orchestration and load balancers

## 📡 API Endpoints

| Method | Path | Description | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Service metadata & theatre identifier | Public |
| `GET` | `/api/auth/health` | Service health status | Public |
| `POST` | `/api/auth/register` | Register a new user account | Public |
| `POST` | `/api/auth/login` | Authenticate user and issue JWT | Public |
| `GET` | `/api/auth/me` | Retrieve current user profile | Bearer JWT |

## ⚙️ Environment Variables

| Variable | Description | Default |
| :--- | :--- | :--- |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://regalcinema_user:regalcinema_password@postgres:5432/regal_cinema` |
| `JWT_SECRET` | Secret key for signing JWT tokens | `regalcinema-super-secret-jwt-key-2026` |

## 🚀 Running Locally & with Docker

### 🐳 Docker
```bash
docker build -t regalcinema-auth-service .
docker run -p 8001:8001 \
  -e DATABASE_URL="postgresql://regalcinema_user:regalcinema_password@postgres:5432/regal_cinema" \
  -e JWT_SECRET="your-secure-secret" \
  regalcinema-auth-service
```

### 💻 Local Development
```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

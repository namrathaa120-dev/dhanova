# DHANOVA - Hyper-Local Business Advisory & Loan-Structuring Assistant
Full-stack project: Flutter (mobile + web) -> FastAPI -> PostgreSQL (SQLite fallback).

## Run backend
    cd backend && pip install -r requirements.txt
    uvicorn app.main:app --reload        # SQLite by default, docs at http://localhost:8000/docs
    pytest                               # API tests
Or everything with Postgres: `docker compose up --build`

## Run frontend
    cd frontend && flutter create . --platforms=web,android   # one-time, generates platform folders
    flutter pub get
    flutter run -d chrome --dart-define=API_URL=http://localhost:8000
(Android emulator: API_URL=http://10.0.2.2:8000)

## Lifecycle -> endpoints
| Stage | Endpoints |
|---|---|
| Auth | POST /auth/register, /auth/login |
| Plan & prevent | POST /market/analyze, CRUD /businesses, GET /businesses/{id}/simulate |
| Finance | POST /businesses/{id}/loan/recommend, /loan/accept |
| Monitor & compare | POST /businesses/{id}/actuals, GET /monitor |
| Recover & adapt | GET /recover, POST /twin/update |

## Notes
- Digital twin = Monte Carlo (NumPy) over 12 months with seasonality, noise, demand/cost shocks.
- Reverse financing = bisection for the largest EMI keeping P(loss month) under your risk tolerance.
- Twin update = scikit-learn Ridge trend forecast blended with old parameters.
- Market data and loan schemes are demo/indicative; plug mandi/weather APIs into `market.py`.
- Not included yet: PostGIS geo queries, Prophet/XGBoost, offline SQLite sync (listed in the deck as future scope).

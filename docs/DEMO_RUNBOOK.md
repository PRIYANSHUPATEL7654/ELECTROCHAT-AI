# ElectroChat AI Demo Runbook

## Safety

This is a demonstration storefront. It does not process payments. Do not enter card numbers, CVVs, UPI IDs, passwords, or other financial information.

## Local startup

Backend:

```powershell
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Frontend:

```powershell
cd frontend
npm.cmd run dev -- --port 5174
```

## Smoke walkthrough

1. Open the storefront.
2. Ask `Show me phones`.
3. Ask `Which one is cheaper?`.
4. Select two products and open comparison.
5. Open an order form and verify the demo-only warning.
6. Open the customer account panel; guest shopping remains available.
7. Open `/admin` and sign in with the password configured in the backend's private `ADMIN_PASSWORD` environment variable.
8. Review Products, Orders, Knowledge, Audit, and notification-event views.

## Verification commands

```powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe backend/tests/test_api_smoke.py
backend/.venv/Scripts/python.exe backend/tests/test_auth_security.py
backend/.venv/Scripts/python.exe backend/tests/test_automation_retries.py
backend/.venv/Scripts/python.exe backend/tests/test_ai_evaluation_100.py
cd frontend
npm.cmd run build
```

## Expected evidence

- 50 seeded products in an isolated database.
- API smoke output ending with successful health, chat, RAG, automation, authentication, and checkout lines.
- AI evaluation score of 100/100.
- Vite production build completes successfully.
- No payment provider page or real transaction appears.

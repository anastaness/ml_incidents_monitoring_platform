# ML Monitor — Frontend

React + TypeScript + Vite frontend for the ML Incidents Monitoring Platform.

## Requirements
- Node.js 20 LTS (18.18+ should also work)
- Running backend API at `http://localhost:8000`
- PostgreSQL and demo seed data if you want to see populated model/incident pages

## Start locally

From the project root:

```bash
# 1. Extract this archive into the project root.
# It will create/replace the frontend/ directory.

# 2. Install frontend dependencies
cd frontend
npm install

# 3. Create local env file (optional; empty value uses Vite proxy)
cp .env.example .env

# 4. Start Vite
npm run dev
```

Open http://localhost:5173.

In another terminal, start the backend from `backend/` using the project's existing instructions, usually:

```bash
cd backend
# activate your virtual environment first
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The Vite dev server proxies `/api` requests to `http://localhost:8000`.
If the backend runs elsewhere, set `VITE_API_URL` in `frontend/.env` and restart Vite.

## Build

```bash
npm run build
npm run preview
```

## Implemented pages

- Login / registration with password requirement hints and API validation
- Overview dashboard (incidents/models from API; illustrative platform health and activity charts)
- Incident list, create, update and delete (backend DAC checks remain authoritative)
- Model catalog from API, with illustrative detail charts and quality indicators
- Owner-only incident permissions and access-request decisions
- Current user's audit events

## Demo metrics notice

Model accuracy, precision, recall, F1, latency, health score and dashboard activity charts are visual demo values only. They are intentionally labelled as demo/sample metrics and are not presented as live model telemetry. The model names/descriptions/statuses are loaded from `/api/models`.

## Notes

- Authentication token is stored in browser `localStorage` as `ml_token`.
- API endpoints match the FastAPI routers currently present in this project.
- Access-control decisions are enforced by the backend, not by hiding buttons in the UI.
- Permission management currently accepts a numeric target user ID because the backend permission endpoint uses `target_user_id` in the URL. A user directory/search endpoint is not currently exposed by the API.
- Access-request review is shown to the incident owner. Request creation for another user is not exposed as a frontend form yet because the API only allows a user who already has access to request permissions on behalf of another target login.

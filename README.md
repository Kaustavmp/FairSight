# FairSight

Firebase + React + Cloud Run scaffolding for the FairSight bias detection dashboard.

## Projects

- `frontend/`: React + Vite app
- `functions/`: Firebase Functions for upload pipeline, simulator wrapper, and Gemini integration
- `backend/`: Python fairness engine and Cloud Run service

## Setup

1. Install dependencies:
   - `cd frontend && npm install`
   - `cd ../functions && npm install`
2. Create `frontend/.env.local` from `frontend/.env.example`.
3. Create `functions/.env` from `functions/.env.example`.
4. Authenticate Firebase CLI and select project `fairlens-494713`.
5. Deploy backend to Cloud Run, then set `FAIRNESS_BACKEND_URL` in `functions/.env`.

## Firebase / GCP commands

```powershell
firebase use fairlens-494713
firebase deploy --only firestore,storage,functions,hosting
gcloud config set project fairlens-494713
gcloud builds submit backend --tag us-central1-docker.pkg.dev/fairlens-494713/fairlens/fairsight-backend
gcloud run deploy fairsight-backend --image us-central1-docker.pkg.dev/fairlens-494713/fairlens/fairsight-backend --platform managed --region us-central1 --allow-unauthenticated
```


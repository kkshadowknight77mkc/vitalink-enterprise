# VitaLink Enterprise — Phase-1 Expanded Scaffold

This Phase-1 expanded scaffold adds request, match, ai services and an operator-frontend stub,
plus Helm/k8s skeletons and a CI workflow skeleton.

Services and ports (dev):
- auth: 8001
- donor: 8002
- request: 8003
- match: 8004
- ai: 8005
- operator-frontend (Next.js dev): 3000

How to run locally (dev):
1. unzip vitalink_enterprise_phase1.zip and cd into the folder
2. Build & start core infra + services:
   docker compose up --build
3. Start the Next.js frontend (optional):
   cd services/operator-frontend && npm install && npm run dev
4. Seed demo data:
   python3 scripts/seed.py

Notes:
- This is a development scaffold. Replace stubs with production-grade implementations before real use.
- For Phase-1, the match service and AI service are demo stubs and do not perform real matching/ML.
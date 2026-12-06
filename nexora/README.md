# NEXORA GLOBAL BUSINESS — Social Platform

This folder contains the Next.js Facebook-style social homepage for NEXORA. It is intentionally isolated from the existing Flask Sojib Editor app at the repository root.

## Local development
- Node.js 20.9+
- cd nexora
- npm install
- npm run dev
- Open http://localhost:3000

## Render deployment
Create a separate Render Web Service connected to this repository, set **Root Directory** to `nexora`, Build Command to `npm install && npm run build`, and Start Command to `npm start`. Choose Node runtime. This will not replace the existing Flask service.

## Current status
The homepage is a UI preview. Posting and liking are local browser state only. Authentication, persistent posts, uploads, moderation, seller/admin permissions, database migrations and payment gateway verification must be implemented and security-tested before production use. Never commit credentials or payment secrets.

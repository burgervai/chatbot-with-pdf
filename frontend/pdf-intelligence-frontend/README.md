# PDF Intelligence Frontend

React + TypeScript + Vite UI for the **PDF Intelligence System**.

This frontend talks to the FastAPI backend (`/upload`, `/query`, etc.) and renders:

- Answer, summary, key points
- Citations
- Retrieved source chunks
- Optional visualization (when backend provides `visualization`)

## Prerequisites

- Node.js 18+
- npm (or pnpm)
- Backend running locally (default: `http://localhost:8000`)

## Configuration

### API base URL

By default the frontend uses:

- `VITE_API_URL` if set
- otherwise falls back to `http://localhost:8000`

Create a `.env` file in this folder (same level as `package.json`) if you want to override:

```bash
VITE_API_URL=http://localhost:8000
```

## Development

Install dependencies:

```bash
npm install
```

Run the dev server:

```bash
npm run dev
```

Vite will print the local URL (typically `http://localhost:5173`).

## Production build

```bash
npm run build
```

Preview the production build locally:

```bash
npm run preview
```

# Hub Frontend

React 18 + TypeScript dashboard for the Agentic AI Hub. Displays real-time agent execution, chat interface, observability feed, and PDF report archive.

## Quick Start

```bash
npm install
npm run dev
```

Opens at http://localhost:5173

## Environment Variables

Create a `.env.local` file:

```
VITE_API_URL=http://localhost:8005
```

## Features

- **Chat Panel** — Send messages to the hub, receive streaming responses with PDF download links
- **Node Tracker** — Live view of current graph node + last 5 completed nodes
- **Observability Feed** — Last 50 tool execution events (errors red-highlighted, warnings yellow)
- **Report Archive** — Browse and download generated PDF reports
- **Health Status** — Real-time per-server MCP connection indicators

## Development

```bash
npm run dev       # Start dev server with hot reload
npm run build     # Production build
npm run preview   # Preview production build
```

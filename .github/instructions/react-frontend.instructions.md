---
description: "Use when writing or reviewing React/TypeScript frontend code — covers component conventions, API integration, SSE streaming, Tailwind CSS, and the hub-frontend dashboard patterns."
applyTo: ["apps/*/src/**/*.ts", "apps/*/src/**/*.tsx"]
---

# React & TypeScript Frontend Standards

Applies to all TypeScript/TSX files in `apps/*/src/`.

## TypeScript Rules

- **Strict mode**: `tsconfig.json` must have `"strict": true`
- No bare `any` type — use `unknown` with type guards if truly dynamic
- Type all component props with interfaces or types
- Type all API response shapes — no implicit `any` from `fetch`

## Component Conventions

```tsx
// Functional components with explicit prop types
interface AccountRowProps {
  account: Account;
  onSelect: (id: string) => void;
}

const AccountRow: React.FC<AccountRowProps> = ({ account, onSelect }) => {
  // ...
};
```

## Hub Frontend — SSE Streaming

Connect to `POST /api/chat` using `EventSource`-style streaming:

```typescript
const response = await fetch('http://localhost:8005/api/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ message }),
});

const reader = response.body!.getReader();
// Parse `data: {json}\n\n` SSE frames
```

## Hub Frontend — SSE Event Types

Handle these event types from the hub:
- `node_start` / `node_end` — Update NodeTracker component
- `tool_result` — Show tool call data in ObsFeed
- `report_ready` — Enable download button with `download_url`
- `agent_message` — Display in ChatPanel
- `error` — Show error state

## Live Polling (Spoke UIs)

All spoke frontend grids (Salesforce, SAP, Workday, Jira) must show a live polling indicator:
- Green pulsing dot in the header
- Poll every **3 seconds** using `setInterval` + cleanup on unmount
- Show loading skeleton on first load, not on subsequent polls

```typescript
useEffect(() => {
  const load = () => fetchData();
  load();
  const id = setInterval(load, 3000);
  return () => clearInterval(id);
}, []);
```

## Error States

- Never show raw stack traces to users
- Use toast notifications for transient errors
- Use inline error messages for field validation
- Always show a loading indicator during async operations

## Tailwind CSS Conventions

- Use Tailwind utility classes — no custom CSS unless absolutely necessary
- Dark theme: hub frontend uses dark background (`bg-gray-900`, `text-gray-100`)
- Enterprise spoke UIs: light theme with brand accent colors

## API Base URLs

```typescript
// Use environment variables, not hardcoded ports
const HUB_API = import.meta.env.VITE_HUB_API_URL ?? 'http://localhost:8005';
const SF_API  = import.meta.env.VITE_SF_API_URL  ?? 'http://localhost:8001';
```

## Prohibited

- ❌ `any` type without explicit justification comment
- ❌ Hardcoded `localhost:PORT` URLs in component code (use env vars)
- ❌ `console.log` left in production code
- ❌ Raw error objects displayed to users
- ❌ Missing loading/error states on async operations

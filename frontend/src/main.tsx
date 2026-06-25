import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, Navigate, Route, Routes, useParams } from 'react-router-dom'
import { Bot, CircleAlert, KeyRound, RefreshCw, Search, ShieldCheck, Wrench } from 'lucide-react'
import './styles.css'

type ApiEnvelope<T> = { status: string; data: T; message?: string }

type ControlPayload = {
  version: string
  base_dir: string
  readiness: Array<{ id: string; label: string; status: string; detail: string }>
  operations: {
    broker: { state: string; quotes_available: boolean; history_available: boolean }
    historify: { count: number; databases: Array<{ path: string; size_bytes: number }> }
    live_execution: { enabled: boolean; broker_routed: boolean }
  }
  notifications: { active: Array<{ id: string; severity: string; title: string; message: string }> }
  broker_limits: {
    orders: {
      max_orders_per_second: number
      max_orders_per_minute: number
      max_orders_per_day: number
      max_modifications_per_order: number
    }
  }
  agent_runtime: { status: string; paper_only: boolean; broker_routed: boolean }
  token_store: { connected: boolean; token_fingerprint?: string | null; redacted: boolean }
}

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  })
  const payload = (await response.json()) as ApiEnvelope<T>
  if (!response.ok || payload.status === 'error') {
    throw new Error(payload.message || `Request failed: ${path}`)
  }
  return payload.data
}

function Layout({ children }: { children: React.ReactNode }) {
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <Bot size={24} />
          <div>
            <strong>Artha Bot</strong>
            <span>standalone v1</span>
          </div>
        </div>
        <nav>
          <Link to="/artha"><Bot size={18} />Artha AI Console</Link>
          <Link to="/helper"><Wrench size={18} />Helper Console</Link>
        </nav>
      </aside>
      <main>{children}</main>
    </div>
  )
}

function ArthaConsole() {
  const [control, setControl] = useState<ControlPayload | null>(null)
  const [ask, setAsk] = useState('')
  const [answer, setAnswer] = useState('')
  const [error, setError] = useState('')

  const load = async () => {
    setError('')
    try {
      setControl(await api<ControlPayload>('/api/artha/mission-control'))
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }

  useEffect(() => {
    load()
  }, [])

  const askArtha = async () => {
    const result = await api<{ response: string }>('/api/artha/intelligence/ask', {
      method: 'POST',
      body: JSON.stringify({ prompt: ask, task: 'operations' }),
    })
    setAnswer(result.response)
  }

  return (
    <Layout>
      <header className="pageHeader">
        <div>
          <h1>Artha AI Console</h1>
          <p>Learning, broker readiness, paper decisions, and Ask Artha in one standalone surface.</p>
        </div>
        <button onClick={load}><RefreshCw size={16} />Refresh</button>
      </header>

      {error && <div className="alert danger"><CircleAlert size={18} />{error}</div>}

      <section className="grid">
        <article className="panel">
          <h2>Broker Boundary</h2>
          <div className="metric">
            <span>Zerodha token</span>
            <strong>{control?.token_store.connected ? 'stored' : 'missing'}</strong>
          </div>
          <div className="metric">
            <span>Live orders</span>
            <strong>{control?.operations.live_execution.broker_routed ? 'enabled' : 'blocked'}</strong>
          </div>
          <p className="muted">Real broker order execution is disabled in v1. Paper/data workflows remain available.</p>
        </article>

        <article className="panel">
          <h2>Readiness</h2>
          {(control?.readiness || []).map((item) => (
            <div className="row" key={item.id}>
              <ShieldCheck size={18} />
              <div>
                <strong>{item.label}</strong>
                <span>{item.status}: {item.detail}</span>
              </div>
            </div>
          ))}
        </article>

        <article className="panel">
          <h2>Zerodha Limits</h2>
          <div className="metric"><span>Orders/sec</span><strong>{control?.broker_limits.orders.max_orders_per_second}</strong></div>
          <div className="metric"><span>Orders/day</span><strong>{control?.broker_limits.orders.max_orders_per_day}</strong></div>
          <div className="metric"><span>Mods/order</span><strong>{control?.broker_limits.orders.max_modifications_per_order}</strong></div>
        </article>

        <article className="panel">
          <h2>Runtime Data</h2>
          <div className="metric"><span>Base dir</span><strong>{control?.base_dir || 'data/artha_bot_1m'}</strong></div>
          <div className="metric"><span>DuckDB files</span><strong>{control?.operations.historify.count ?? 0}</strong></div>
        </article>
      </section>

      <section className="panel wide">
        <h2>Ask Artha</h2>
        <textarea value={ask} onChange={(event) => setAsk(event.target.value)} placeholder="Ask Artha to inspect operations, data readiness, or paper boundaries" />
        <button onClick={askArtha}><KeyRound size={16} />Ask</button>
        {answer && <pre>{answer}</pre>}
      </section>

      <section className="panel wide">
        <h2>Active Alerts</h2>
        {control?.notifications.active.length ? (
          control.notifications.active.map((notice) => (
            <div className="alert" key={notice.id}>{notice.title}: {notice.message}</div>
          ))
        ) : (
          <p className="muted">No active alerts.</p>
        )}
      </section>
    </Layout>
  )
}

function HelperConsole() {
  const [health, setHealth] = useState<any>(null)
  const [movers, setMovers] = useState<any[]>([])

  const load = async () => {
    const [healthPayload, moversPayload] = await Promise.all([
      api<any>('/api/helper/pipeline-health'),
      api<{ movers: any[] }>('/api/helper/movers/live'),
    ])
    setHealth(healthPayload)
    setMovers(moversPayload.movers || [])
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <Layout>
      <header className="pageHeader">
        <div>
          <h1>Helper Console</h1>
          <p>Volatile mover research and pipeline checks for the standalone Artha stack.</p>
        </div>
        <button onClick={load}><RefreshCw size={16} />Refresh</button>
      </header>
      <section className="grid">
        <article className="panel">
          <h2>Pipeline</h2>
          <div className="metric"><span>Status</span><strong>{health?.overall || 'loading'}</strong></div>
          {(health?.checks || []).map((check: any) => (
            <div className="row" key={check.name}><ShieldCheck size={18} /><span>{check.name}: {check.status}</span></div>
          ))}
        </article>
        <article className="panel">
          <h2>Live Movers</h2>
          {movers.map((mover) => (
            <Link className="stockLink" key={mover.symbol} to={`/helper/stock/${mover.symbol}`}>
              <Search size={16} />{mover.symbol} <span>{mover.exchange}</span>
            </Link>
          ))}
        </article>
      </section>
    </Layout>
  )
}

function StockDetail() {
  const { symbol = '' } = useParams()
  const [decisions, setDecisions] = useState<any>(null)
  useEffect(() => {
    api(`/api/helper/ai-decisions/${encodeURIComponent(symbol)}`).then(setDecisions)
  }, [symbol])
  return (
    <Layout>
      <header className="pageHeader">
        <div>
          <h1>{symbol.toUpperCase()}</h1>
          <p>Helper Console stock detail</p>
        </div>
      </header>
      <section className="panel wide">
        <pre>{JSON.stringify(decisions, null, 2)}</pre>
      </section>
    </Layout>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/artha" replace />} />
        <Route path="/login" element={<Navigate to="/artha" replace />} />
        <Route path="/artha" element={<ArthaConsole />} />
        <Route path="/helper" element={<HelperConsole />} />
        <Route path="/helper/stock/:symbol" element={<StockDetail />} />
      </Routes>
    </BrowserRouter>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>
)


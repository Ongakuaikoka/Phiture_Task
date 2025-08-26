import { useEffect, useMemo, useState } from 'react'

type Product = {
  id: number
  name: string
  category: string
  price: number
  rating: number
}

type Toast = { message: string; type: 'success' | 'error' } | null
type TeamResponse = { budget: number; total_price: number; products: Product[] }

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000'

export default function Home() {
  const [budget, setBudget] = useState<number>(500)
  const [team, setTeam] = useState<Product[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState<boolean>(false)
  const [toast, setToast] = useState<Toast>(null)
  const [serverTotal, setServerTotal] = useState<number | null>(null)

  const [sortKey, setSortKey] = useState<'price' | 'rating'>('rating')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc')

  const sortedTeam = useMemo(() => {
    if (!team) return null
    const t = [...team]
    t.sort((a, b) => {
      const va = a[sortKey]
      const vb = b[sortKey]
      if (va === vb) return 0
      const cmp = va < vb ? -1 : 1
      return sortDir === 'asc' ? cmp : -cmp
    })
    return t
  }, [team, sortKey, sortDir])

  const totalCost = useMemo(() => {
    if (!team) return 0
    return serverTotal ?? team.reduce((sum, p) => sum + p.price, 0)
  }, [team, serverTotal])

  useEffect(() => {
    if (!toast) return
    const t = setTimeout(() => setToast(null), 3000)
    return () => clearTimeout(t)
  }, [toast])

  const fetchTeam = async () => {
    if (!Number.isFinite(budget) || budget <= 0) {
      setError('Please enter a positive budget.')
      setToast({ message: 'Please enter a positive budget.', type: 'error' })
      return
    }
    setLoading(true)
    setError(null)
    setTeam(null)
    setServerTotal(null)
    try {
      const res = await fetch(`${API_BASE}/team-builder?budget=${encodeURIComponent(budget)}`)
      if (!res.ok) {
        const data = await res.json().catch(() => ({}))
        throw new Error(data.detail || `Request failed (${res.status})`)
      }

      const data: TeamResponse = await res.json()
      let products: Product[] = []
      let totalFromServer: number | null = null
  
      if (Array.isArray(data)) {
        products = data
      } else if (data && Array.isArray(data.products)) {
        products = data.products
        totalFromServer = typeof data.total_price === 'number' ? data.total_price : null
      } else {
        throw new Error('Unexpected API response shape')
      }
  
      setTeam(data.products)
      setServerTotal(typeof data.total_price === 'number' ? data.total_price : null)
  
      const totalForToast = totalFromServer ?? products.reduce((s, p) => s + p.price, 0)
      setToast({
        message: `Team built: ${data.products.length} items, total $${(data.total_price ?? 0).toFixed(2)}.`,
        type: 'success'
      })    } catch (e: any) {
      const msg = e?.message || 'Unknown error'
      setError(msg)
      setToast({ message: msg, type: 'error' })
    } finally {
      setLoading(false)
    }
  }
  

  return (
    <div className="container">
      <h1>Fantasy Store Team Builder</h1>
      <p>Enter a budget and build a 5-product team across distinct categories.</p>

      <div className="controls">
        <label htmlFor="budget">Budget:</label>
        <input
          id="budget"
          type="number"
          min={0}
          value={budget}
          onChange={(e) => setBudget(parseFloat(e.target.value))}
        />
        <button className="button" onClick={fetchTeam} disabled={loading}>
          {loading ? 'Building…' : 'Build Team'}
        </button>

        <span className="smallmuted" style={{marginLeft: 8}}>Sort by:</span>
        <select className="select" value={sortKey} onChange={(e) => setSortKey(e.target.value as 'price' | 'rating')}>
          <option value="rating">Rating</option>
          <option value="price">Price</option>
        </select>
        <button className="button" onClick={() => setSortDir(d => d === 'asc' ? 'desc' : 'asc')}>
          {sortDir === 'asc' ? 'Asc ▲' : 'Desc ▼'}
        </button>
      </div>

      {error && <p style={{ color: 'red' }}>{error}</p>}

      {sortedTeam && (
        <>
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Category</th>
                <th>Price</th>
                <th>Rating</th>
              </tr>
            </thead>
            <tbody>
              {sortedTeam.map((p) => (
                <tr key={p.id}>
                  <td>{p.name}</td>
                  <td>{p.category}</td>
                  <td>${p.price.toFixed(2)}</td>
                  <td>{p.rating.toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p><strong>Total cost:</strong> ${totalCost.toFixed(2)}</p>
        </>
      )}

      {toast && (
        <div role="status" className={`toast ${toast.type}`}>
          {toast.message}
        </div>
      )}
    </div>
  )
}

import { useEffect, useState } from 'react'
import { modelsApi, testsApi, type LLMConfig, type Suite, type Category } from '../lib/api'

export default function TestRunner() {
  const [models, setModels] = useState<LLMConfig[]>([])
  const [suites, setSuites] = useState<Suite[]>([])
  const [categories, setCategories] = useState<Category[]>([])
  const [loading, setLoading] = useState(true)

  // Form state
  const [showAddModel, setShowAddModel] = useState(false)
  const [newModel, setNewModel] = useState({ name: '', provider: 'openai', model_id: '', api_key_ref: '', endpoint_url: '' })
  const [selectedModel, setSelectedModel] = useState('')
  const [selectedSuites, setSelectedSuites] = useState<string[]>([])
  const [selectedCategories, setSelectedCategories] = useState<string[]>([])
  const [estimate, setEstimate] = useState<{ total_prompts: number; estimated_cost_usd: number } | null>(null)
  const [running, setRunning] = useState(false)
  const [runResult, setRunResult] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([modelsApi.list(), testsApi.suites(), testsApi.categories()])
      .then(([m, s, c]) => {
        setModels(m)
        setSuites(s)
        setCategories(c)
        if (s.length) setSelectedSuites(s.map(x => x.name))
        if (c.length) setSelectedCategories(c.slice(0, 2).map(x => x.value))
      })
      .finally(() => setLoading(false))
  }, [])

  const handleAddModel = async () => {
    try {
      const created = await modelsApi.create({
        name: newModel.name,
        provider: newModel.provider,
        model_id: newModel.model_id,
        endpoint_url: newModel.endpoint_url || null,
        config_json: null,
      })
      setModels(prev => [created, ...prev])
      setSelectedModel(created.id)
      setShowAddModel(false)
      setNewModel({ name: '', provider: 'openai', model_id: '', api_key_ref: '', endpoint_url: '' })
    } catch (e: any) {
      alert(e.message)
    }
  }

  const handleEstimate = async () => {
    if (!selectedModel) return
    try {
      const est = await testsApi.estimate({ llm_config_id: selectedModel, test_suites: selectedSuites, categories: selectedCategories })
      setEstimate(est)
    } catch (e: any) {
      alert(e.message)
    }
  }

  const handleRun = async () => {
    if (!selectedModel) return
    setRunning(true)
    setRunResult(null)
    try {
      const run = await testsApi.run({ llm_config_id: selectedModel, test_suites: selectedSuites, categories: selectedCategories })
      setRunResult(`Test run started! ID: ${run.id}. Check Results page for progress.`)
    } catch (e: any) {
      setRunResult(`Error: ${e.message}`)
    } finally {
      setRunning(false)
    }
  }

  const toggleSuite = (name: string) => setSelectedSuites(prev =>
    prev.includes(name) ? prev.filter(s => s !== name) : [...prev, name]
  )
  const toggleCategory = (value: string) => setSelectedCategories(prev =>
    prev.includes(value) ? prev.filter(c => c !== value) : [...prev, value]
  )

  if (loading) return <div className="animate-pulse text-gray-500">Loading...</div>

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Test Runner</h2>
        <p className="text-gray-600 mt-1">Configure and launch bias tests against an LLM.</p>
      </div>

      {/* Step 1: Select/Add Model */}
      <section className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">1. Select Model</h3>
        <div className="flex gap-3 items-end">
          <div className="flex-1">
            <select
              value={selectedModel}
              onChange={e => setSelectedModel(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            >
              <option value="">Select a model...</option>
              {models.map(m => (
                <option key={m.id} value={m.id}>{m.name} ({m.provider}/{m.model_id})</option>
              ))}
            </select>
          </div>
          <button onClick={() => setShowAddModel(!showAddModel)} className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700">
            + Add Model
          </button>
        </div>

        {showAddModel && (
          <div className="bg-gray-50 rounded-lg p-4 space-y-3 border border-gray-200">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <input placeholder="Display Name" value={newModel.name} onChange={e => setNewModel(p => ({ ...p, name: e.target.value }))} className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
              <select value={newModel.provider} onChange={e => setNewModel(p => ({ ...p, provider: e.target.value }))} className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic</option>
                <option value="ollama">Ollama (Local)</option>
                <option value="custom">Custom</option>
              </select>
              <input placeholder="Model ID (e.g., gpt-4o)" value={newModel.model_id} onChange={e => setNewModel(p => ({ ...p, model_id: e.target.value }))} className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
              <input placeholder="Endpoint URL (optional)" value={newModel.endpoint_url} onChange={e => setNewModel(p => ({ ...p, endpoint_url: e.target.value }))} className="border border-gray-300 rounded-lg px-3 py-2 text-sm" />
            </div>
            <button onClick={handleAddModel} className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700">
              Save Model
            </button>
          </div>
        )}
      </section>

      {/* Step 2: Select Test Suites */}
      <section className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">2. Select Test Suites</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {suites.map(s => (
            <label key={s.name} className={`flex items-start gap-3 p-3 rounded-lg border cursor-pointer transition-colors ${selectedSuites.includes(s.name) ? 'border-indigo-300 bg-indigo-50' : 'border-gray-200 hover:bg-gray-50'}`}>
              <input type="checkbox" checked={selectedSuites.includes(s.name)} onChange={() => toggleSuite(s.name)} className="mt-0.5 rounded border-gray-300 text-indigo-600" />
              <div>
                <div className="font-medium text-sm text-gray-900 capitalize">{s.name.replace(/_/g, ' ')}</div>
                <div className="text-xs text-gray-500 mt-0.5">{s.description}</div>
              </div>
            </label>
          ))}
        </div>
      </section>

      {/* Step 3: Select Categories */}
      <section className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">3. Select Bias Categories</h3>
        <div className="flex flex-wrap gap-2">
          {categories.map(c => (
            <button
              key={c.value}
              onClick={() => toggleCategory(c.value)}
              className={`px-3 py-1.5 rounded-full text-sm font-medium transition-colors ${selectedCategories.includes(c.value) ? 'bg-indigo-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'}`}
            >
              {c.label}
            </button>
          ))}
        </div>
      </section>

      {/* Step 4: Estimate & Run */}
      <section className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">4. Run Tests</h3>
        <div className="flex gap-3">
          <button onClick={handleEstimate} disabled={!selectedModel} className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200 disabled:opacity-50">
            Estimate Cost
          </button>
          <button onClick={handleRun} disabled={!selectedModel || running} className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50">
            {running ? 'Starting...' : 'Run Bias Tests'}
          </button>
        </div>
        {estimate && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm">
            <span className="font-semibold text-blue-700">Estimate:</span>{' '}
            {estimate.total_prompts} prompts · ~${estimate.estimated_cost_usd.toFixed(4)} USD
          </div>
        )}
        {runResult && (
          <div className={`rounded-lg p-3 text-sm ${runResult.startsWith('Error') ? 'bg-red-50 border border-red-200 text-red-700' : 'bg-green-50 border border-green-200 text-green-700'}`}>
            {runResult}
          </div>
        )}
      </section>
    </div>
  )
}

import { useEffect, useState } from 'react'
import { modelsApi, compareApi, type LLMConfig, type ComparisonData } from '../lib/api'
import BiasRadarChart from '../components/BiasRadarChart'
import ComparisonTable from '../components/ComparisonTable'

const COLORS = ['#6366f1', '#f43f5e', '#10b981', '#f59e0b', '#8b5cf6', '#06b6d4']

export default function Compare() {
  const [models, setModels] = useState<LLMConfig[]>([])
  const [selected, setSelected] = useState<string[]>([])
  const [comparisonName, setComparisonName] = useState('')
  const [compData, setCompData] = useState<ComparisonData | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    modelsApi.list().then(setModels)
  }, [])

  const toggleModel = (id: string) => setSelected(prev =>
    prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
  )

  const handleCompare = async () => {
    if (selected.length < 2) return alert('Select at least 2 models.')
    setLoading(true)
    try {
      const comp = await compareApi.create({
        name: comparisonName || `Comparison ${new Date().toLocaleString()}`,
        llm_config_ids: selected,
      })
      const data = await compareApi.get(comp.id)
      setCompData(data)
    } catch (e: any) {
      alert(e.message)
    } finally {
      setLoading(false)
    }
  }

  // Build chart & table data
  const allCategories = compData
    ? [...new Set(compData.models.flatMap(m => Object.keys(m.by_category)))]
    : []

  const radarData = allCategories.map(cat => {
    const row: { category: string; [modelName: string]: string | number } = {
      category: cat.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
    }
    compData?.models.forEach(m => {
      row[m.model_name] = m.by_category[cat] ?? 0
    })
    return row
  })

  const radarModels = compData?.models.map((m, i) => ({
    name: m.model_name,
    color: COLORS[i % COLORS.length],
  })) || []

  const tableModels = compData?.models.map(m => ({
    name: m.model_name,
    scores: m.by_category,
  })) || []

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Compare Models</h2>
        <p className="text-gray-600 mt-1">Side-by-side bias comparison across models.</p>
      </div>

      {/* Model selection */}
      <section className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Select Models to Compare</h3>
        <div className="flex flex-wrap gap-2">
          {models.map(m => (
            <button
              key={m.id}
              onClick={() => toggleModel(m.id)}
              className={`px-3 py-1.5 rounded-full text-sm font-medium transition-colors ${selected.includes(m.id) ? 'bg-indigo-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'}`}
            >
              {m.name}
            </button>
          ))}
        </div>
        <div className="flex gap-3 items-end">
          <input
            placeholder="Comparison name (optional)"
            value={comparisonName}
            onChange={e => setComparisonName(e.target.value)}
            className="flex-1 max-w-sm border border-gray-300 rounded-lg px-3 py-2 text-sm"
          />
          <button
            onClick={handleCompare}
            disabled={selected.length < 2 || loading}
            className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
          >
            {loading ? 'Loading...' : 'Compare'}
          </button>
        </div>
      </section>

      {compData && (
        <>
          {/* Overall scores */}
          <section className="bg-white rounded-xl border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Overall Bias Scores</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {compData.models.map((m, i) => (
                <div key={m.model_id} className="text-center">
                  <div className="text-sm text-gray-500">{m.model_name}</div>
                  <div className="text-3xl font-bold mt-1" style={{ color: COLORS[i % COLORS.length] }}>
                    {(m.overall_avg_bias * 100).toFixed(0)}
                  </div>
                  <div className="text-xs text-gray-400">{m.provider}/{m.model_identifier}</div>
                </div>
              ))}
            </div>
          </section>

          {/* Radar chart */}
          <section className="bg-white rounded-xl border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Bias Profile Radar</h3>
            <BiasRadarChart data={radarData} models={radarModels} />
          </section>

          {/* Comparison table */}
          <section className="bg-white rounded-xl border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Category Comparison</h3>
            <ComparisonTable categories={allCategories} models={tableModels} />
          </section>
        </>
      )}
    </div>
  )
}

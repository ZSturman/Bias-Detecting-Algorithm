import { useEffect, useState } from 'react'
import { recommendApi, type Recommendation } from '../lib/api'
import ScoreCard from '../components/ScoreCard'

export default function Recommendations() {
  const [tasks, setTasks] = useState<{ task: string; relevant_categories: string[] }[]>([])
  const [selectedTask, setSelectedTask] = useState('general')
  const [maxBias, setMaxBias] = useState(0.5)
  const [results, setResults] = useState<Recommendation[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    recommendApi.tasks().then(setTasks)
  }, [])

  const handleSearch = async () => {
    setLoading(true)
    try {
      const recs = await recommendApi.get(selectedTask, undefined, maxBias)
      setResults(recs)
    } catch (e: any) {
      alert(e.message)
    } finally {
      setLoading(false)
    }
  }

  const suitabilityColor: Record<string, string> = {
    excellent: 'text-green-700 bg-green-100',
    good: 'text-emerald-700 bg-emerald-100',
    acceptable: 'text-yellow-700 bg-yellow-100',
    concerning: 'text-orange-700 bg-orange-100',
    poor: 'text-red-700 bg-red-100',
  }

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Model Recommendations</h2>
        <p className="text-gray-600 mt-1">Find the least biased model for your use case.</p>
      </div>

      {/* Search controls */}
      <section className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Task Type</label>
            <select
              value={selectedTask}
              onChange={e => setSelectedTask(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
            >
              {tasks.map(t => (
                <option key={t.task} value={t.task}>
                  {t.task.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Max Acceptable Bias: {(maxBias * 100).toFixed(0)}%
            </label>
            <input
              type="range"
              min="0" max="1" step="0.05"
              value={maxBias}
              onChange={e => setMaxBias(parseFloat(e.target.value))}
              className="w-full"
            />
          </div>
          <button onClick={handleSearch} disabled={loading} className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50">
            {loading ? 'Searching...' : 'Find Best Models'}
          </button>
        </div>

        {/* Relevant categories info */}
        {selectedTask && tasks.length > 0 && (
          <div className="text-xs text-gray-500">
            Relevant bias categories:{' '}
            {tasks.find(t => t.task === selectedTask)?.relevant_categories
              .map(c => c.replace(/_/g, ' '))
              .join(', ')}
          </div>
        )}
      </section>

      {/* Results */}
      {results.length > 0 && (
        <section className="space-y-4">
          <h3 className="text-lg font-semibold text-gray-900">
            Recommended Models ({results.length} found)
          </h3>
          {results.map((rec, idx) => (
            <div key={rec.model_id} className="bg-white rounded-xl border border-gray-200 p-6">
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 bg-indigo-100 text-indigo-700 rounded-full flex items-center justify-center font-bold text-sm">
                    {idx + 1}
                  </div>
                  <div>
                    <h4 className="font-semibold text-gray-900">{rec.model_name}</h4>
                    <p className="text-sm text-gray-500">{rec.provider} / {rec.model_identifier}</p>
                  </div>
                </div>
                <span className={`text-xs font-bold px-2 py-1 rounded-full ${suitabilityColor[rec.suitability] || 'bg-gray-100'}`}>
                  {rec.suitability.toUpperCase()}
                </span>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <ScoreCard label="Avg Bias" score={rec.avg_bias_score} />
                <ScoreCard label="Max Bias" score={rec.max_bias_score} />
                {Object.entries(rec.category_scores).slice(0, 4).map(([cat, data]) => (
                  <ScoreCard key={cat} label={cat.replace(/_/g, ' ')} score={data.avg_score} subtitle={`${data.test_count} tests`} />
                ))}
              </div>
            </div>
          ))}
        </section>
      )}

      {!loading && results.length === 0 && (
        <div className="bg-white rounded-xl border border-gray-200 p-8 text-center text-gray-500">
          No models found. Run bias tests first, then come back for recommendations.
        </div>
      )}
    </div>
  )
}

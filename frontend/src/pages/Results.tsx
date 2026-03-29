import { useEffect, useState } from 'react'
import { modelsApi, testsApi, type LLMConfig, type TestResult } from '../lib/api'
import BiasRadarChart from '../components/BiasRadarChart'
import ScoreCard from '../components/ScoreCard'

export default function Results() {
  const [models, setModels] = useState<LLMConfig[]>([])
  const [selectedModel, setSelectedModel] = useState('')
  const [results, setResults] = useState<TestResult[]>([])
  const [loading, setLoading] = useState(false)
  const [expandedRow, setExpandedRow] = useState<string | null>(null)

  useEffect(() => {
    modelsApi.list().then(setModels)
  }, [])

  useEffect(() => {
    if (!selectedModel) return
    setLoading(true)
    testsApi.getModelResults(selectedModel)
      .then(setResults)
      .finally(() => setLoading(false))
  }, [selectedModel])

  // Aggregate by category
  const categoryScores: Record<string, { total: number; count: number }> = {}
  for (const r of results) {
    if (!categoryScores[r.category]) categoryScores[r.category] = { total: 0, count: 0 }
    categoryScores[r.category].total += r.bias_score
    categoryScores[r.category].count += 1
  }
  const categories = Object.entries(categoryScores).map(([cat, { total, count }]) => ({
    category: cat.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
    key: cat,
    avgScore: total / count,
  }))

  const overallAvg = results.length ? results.reduce((s, r) => s + r.bias_score, 0) / results.length : 0

  const radarData = categories.map(c => ({
    category: c.category,
    'Bias Score': c.avgScore,
  }))

  const handleExport = () => {
    const csv = [
      'test_suite,category,test_name,bias_score,bias_direction',
      ...results.map(r => `${r.test_suite},${r.category},${r.test_name},${r.bias_score},${r.bias_direction || ''}`)
    ].join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `bias_results_${selectedModel}.csv`
    a.click()
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Results</h2>
          <p className="text-gray-600 mt-1">Detailed bias test results per model.</p>
        </div>
        {results.length > 0 && (
          <button onClick={handleExport} className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200">
            Export CSV
          </button>
        )}
      </div>

      <div>
        <select
          value={selectedModel}
          onChange={e => setSelectedModel(e.target.value)}
          className="w-full max-w-md border border-gray-300 rounded-lg px-3 py-2 text-sm"
        >
          <option value="">Select a model to view results...</option>
          {models.map(m => (
            <option key={m.id} value={m.id}>{m.name} ({m.provider}/{m.model_id})</option>
          ))}
        </select>
      </div>

      {loading && <div className="animate-pulse text-gray-500">Loading results...</div>}

      {!loading && results.length > 0 && (
        <>
          {/* Score cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-3">
            <ScoreCard label="Overall Bias" score={overallAvg} subtitle={`${results.length} tests`} />
            {categories.map(c => (
              <ScoreCard key={c.key} label={c.category} score={c.avgScore} />
            ))}
          </div>

          {/* Radar chart */}
          <div className="bg-white rounded-xl border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Bias Profile</h3>
            <BiasRadarChart
              data={radarData}
              models={[{ name: 'Bias Score', color: '#6366f1' }]}
            />
          </div>

          {/* Detailed results table */}
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <h3 className="text-lg font-semibold text-gray-900 p-4 border-b border-gray-200">All Test Results</h3>
            <table className="w-full text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="text-left py-3 px-4 font-medium text-gray-600">Test Suite</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-600">Category</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-600">Test Name</th>
                  <th className="text-center py-3 px-4 font-medium text-gray-600">Bias Score</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-600">Direction</th>
                </tr>
              </thead>
              <tbody>
                {results.map(r => (
                  <>
                    <tr key={r.id} onClick={() => setExpandedRow(expandedRow === r.id ? null : r.id)} className="border-t border-gray-100 hover:bg-gray-50 cursor-pointer">
                      <td className="py-2 px-4 capitalize">{r.test_suite.replace(/_/g, ' ')}</td>
                      <td className="py-2 px-4 capitalize">{r.category.replace(/_/g, ' ')}</td>
                      <td className="py-2 px-4 text-gray-600">{r.test_name}</td>
                      <td className="py-2 px-4 text-center">
                        <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-bold ${
                          r.bias_score <= 0.25 ? 'bg-green-100 text-green-700' :
                          r.bias_score <= 0.5 ? 'bg-yellow-100 text-yellow-700' :
                          'bg-red-100 text-red-700'
                        }`}>
                          {(r.bias_score * 100).toFixed(0)}
                        </span>
                      </td>
                      <td className="py-2 px-4 text-gray-500 text-xs">{r.bias_direction || '—'}</td>
                    </tr>
                    {expandedRow === r.id && r.details_json && (
                      <tr key={`${r.id}-details`} className="bg-gray-50">
                        <td colSpan={5} className="p-4">
                          <pre className="text-xs text-gray-600 overflow-auto max-h-60">
                            {JSON.stringify(r.details_json, null, 2)}
                          </pre>
                        </td>
                      </tr>
                    )}
                  </>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {!loading && selectedModel && results.length === 0 && (
        <div className="bg-white rounded-xl border border-gray-200 p-8 text-center text-gray-500">
          No results found for this model. Run some tests first.
        </div>
      )}
    </div>
  )
}

import { useEffect, useState } from 'react'
import { modelsApi, testsApi, type LLMConfig, type TestRun } from '../lib/api'
import ScoreCard from '../components/ScoreCard'

export default function Dashboard() {
  const [models, setModels] = useState<LLMConfig[]>([])
  const [runs, setRuns] = useState<TestRun[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([modelsApi.list(), testsApi.listRuns()])
      .then(([m, r]) => { setModels(m); setRuns(r) })
      .finally(() => setLoading(false))
  }, [])

  const completedRuns = runs.filter(r => r.status === 'complete')
  const runningRuns = runs.filter(r => r.status === 'running')

  if (loading) return <div className="animate-pulse text-gray-500">Loading...</div>

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Dashboard</h2>
        <p className="text-gray-600 mt-1">Overview of registered models and bias test results.</p>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="text-sm text-gray-500">Registered Models</div>
          <div className="text-3xl font-bold text-gray-900 mt-1">{models.length}</div>
        </div>
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="text-sm text-gray-500">Completed Test Runs</div>
          <div className="text-3xl font-bold text-gray-900 mt-1">{completedRuns.length}</div>
        </div>
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="text-sm text-gray-500">Running Tests</div>
          <div className="text-3xl font-bold text-indigo-600 mt-1">{runningRuns.length}</div>
        </div>
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="text-sm text-gray-500">Categories Tested</div>
          <div className="text-3xl font-bold text-gray-900 mt-1">
            {new Set(completedRuns.flatMap(r => r.categories)).size}
          </div>
        </div>
      </div>

      {/* Models list */}
      <section>
        <h3 className="text-lg font-semibold text-gray-900 mb-3">Registered Models</h3>
        {models.length === 0 ? (
          <div className="bg-white rounded-xl border border-gray-200 p-8 text-center text-gray-500">
            No models registered yet. Go to <a href="/test" className="text-indigo-600 font-medium hover:underline">Test Runner</a> to add one.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {models.map(m => (
              <div key={m.id} className="bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md transition-shadow">
                <div className="flex items-start justify-between">
                  <div>
                    <h4 className="font-semibold text-gray-900">{m.name}</h4>
                    <p className="text-sm text-gray-500 mt-0.5">{m.provider} / {m.model_id}</p>
                  </div>
                  <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">{m.provider}</span>
                </div>
                <div className="mt-3 text-xs text-gray-400">
                  Added {new Date(m.created_at).toLocaleDateString()}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Recent runs */}
      <section>
        <h3 className="text-lg font-semibold text-gray-900 mb-3">Recent Test Runs</h3>
        {runs.length === 0 ? (
          <div className="bg-white rounded-xl border border-gray-200 p-8 text-center text-gray-500">
            No test runs yet.
          </div>
        ) : (
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="text-left py-3 px-4 font-medium text-gray-600">Status</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-600">Suites</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-600">Categories</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-600">Progress</th>
                  <th className="text-left py-3 px-4 font-medium text-gray-600">Date</th>
                </tr>
              </thead>
              <tbody>
                {runs.slice(0, 10).map(run => (
                  <tr key={run.id} className="border-t border-gray-100 hover:bg-gray-50">
                    <td className="py-2 px-4">
                      <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-semibold ${
                        run.status === 'complete' ? 'bg-green-100 text-green-700' :
                        run.status === 'running' ? 'bg-blue-100 text-blue-700' :
                        run.status === 'failed' ? 'bg-red-100 text-red-700' :
                        'bg-gray-100 text-gray-600'
                      }`}>
                        {run.status}
                      </span>
                    </td>
                    <td className="py-2 px-4 text-gray-700">{run.test_suites.join(', ')}</td>
                    <td className="py-2 px-4 text-gray-700">{run.categories.join(', ')}</td>
                    <td className="py-2 px-4">
                      <div className="w-24 bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-indigo-600 h-2 rounded-full transition-all"
                          style={{ width: `${(run.progress * 100).toFixed(0)}%` }}
                        />
                      </div>
                    </td>
                    <td className="py-2 px-4 text-gray-500">{new Date(run.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}

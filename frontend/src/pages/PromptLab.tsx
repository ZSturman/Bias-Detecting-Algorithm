import { useState, useEffect } from 'react'
import { promptsApi } from '../lib/api'
import PromptDiff from '../components/PromptDiff'

export default function PromptLab() {
  const [prompt, setPrompt] = useState('')
  const [rewriteResult, setRewriteResult] = useState<{
    original: string; rewritten: string; bias_flags: string[];
    explanation: string; severity: string; confidence: number;
  } | null>(null)
  const [taskDesc, setTaskDesc] = useState('')
  const [suggestions, setSuggestions] = useState<{ prompt: string; use_case: string }[]>([])
  const [tips, setTips] = useState<string[]>([])
  const [templates, setTemplates] = useState<{ category: string; name: string; template: string; placeholders: string[] }[]>([])
  const [templateCategories, setTemplateCategories] = useState<string[]>([])
  const [selectedTemplateCat, setSelectedTemplateCat] = useState<string>('')
  const [analyzing, setAnalyzing] = useState(false)
  const [suggesting, setSuggesting] = useState(false)

  useEffect(() => {
    promptsApi.templateCategories().then(setTemplateCategories)
    promptsApi.templates().then(setTemplates)
  }, [])

  const handleRewrite = async () => {
    if (!prompt.trim()) return
    setAnalyzing(true)
    setRewriteResult(null)
    try {
      const result = await promptsApi.rewrite(prompt)
      setRewriteResult(result)
    } catch (e: any) {
      alert(e.message)
    } finally {
      setAnalyzing(false)
    }
  }

  const handleSuggest = async () => {
    if (!taskDesc.trim()) return
    setSuggesting(true)
    setSuggestions([])
    setTips([])
    try {
      const result = await promptsApi.suggest(taskDesc)
      setSuggestions(result.suggestions || [])
      setTips(result.tips || [])
    } catch (e: any) {
      alert(e.message)
    } finally {
      setSuggesting(false)
    }
  }

  const filteredTemplates = selectedTemplateCat
    ? templates.filter(t => t.category === selectedTemplateCat)
    : templates

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Prompt Lab</h2>
        <p className="text-gray-600 mt-1">Analyze prompts for bias, get rewrites, and browse templates.</p>
      </div>

      {/* Rewriter section */}
      <section className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Analyze & Rewrite</h3>
        <textarea
          value={prompt}
          onChange={e => setPrompt(e.target.value)}
          placeholder="Paste a prompt here to analyze it for potential bias..."
          rows={5}
          className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm resize-y"
        />
        <button onClick={handleRewrite} disabled={analyzing || !prompt.trim()} className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50">
          {analyzing ? 'Analyzing...' : 'Analyze for Bias'}
        </button>

        {rewriteResult && (
          <PromptDiff
            original={rewriteResult.original}
            rewritten={rewriteResult.rewritten}
            explanation={rewriteResult.explanation}
            biasFlags={rewriteResult.bias_flags}
            severity={rewriteResult.severity}
            confidence={rewriteResult.confidence}
          />
        )}
      </section>

      {/* Suggestions section */}
      <section className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Get Prompt Suggestions</h3>
        <textarea
          value={taskDesc}
          onChange={e => setTaskDesc(e.target.value)}
          placeholder="Describe what you need the LLM to do (e.g., 'Screen resumes for a software engineering position')..."
          rows={3}
          className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm resize-y"
        />
        <button onClick={handleSuggest} disabled={suggesting || !taskDesc.trim()} className="px-4 py-2 bg-emerald-600 text-white rounded-lg text-sm font-medium hover:bg-emerald-700 disabled:opacity-50">
          {suggesting ? 'Generating...' : 'Get Suggestions'}
        </button>

        {suggestions.length > 0 && (
          <div className="space-y-3">
            {suggestions.map((s, i) => (
              <div key={i} className="bg-gray-50 border border-gray-200 rounded-lg p-4">
                <div className="text-xs text-gray-500 font-medium mb-1">{s.use_case}</div>
                <div className="text-sm font-mono text-gray-800 whitespace-pre-wrap">{s.prompt}</div>
                <button
                  onClick={() => { setPrompt(s.prompt); window.scrollTo({ top: 0, behavior: 'smooth' }) }}
                  className="mt-2 text-xs text-indigo-600 hover:underline"
                >
                  Use this prompt in Analyzer →
                </button>
              </div>
            ))}
            {tips.length > 0 && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                <h4 className="text-sm font-semibold text-blue-700 mb-1">Tips</h4>
                <ul className="list-disc list-inside text-sm text-blue-600 space-y-0.5">
                  {tips.map((tip, i) => <li key={i}>{tip}</li>)}
                </ul>
              </div>
            )}
          </div>
        )}
      </section>

      {/* Templates */}
      <section className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-gray-900">Template Library</h3>
          <select
            value={selectedTemplateCat}
            onChange={e => setSelectedTemplateCat(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
          >
            <option value="">All categories</option>
            {templateCategories.map(c => (
              <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>
            ))}
          </select>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filteredTemplates.map((t, i) => (
            <div key={i} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
              <div className="flex items-center gap-2 mb-2">
                <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full capitalize">{t.category}</span>
                <span className="font-medium text-sm text-gray-900">{t.name}</span>
              </div>
              <div className="text-xs font-mono text-gray-600 whitespace-pre-wrap max-h-32 overflow-y-auto">
                {t.template}
              </div>
              <div className="mt-2 flex items-center gap-2">
                <span className="text-xs text-gray-400">Placeholders: {t.placeholders.join(', ')}</span>
                <button
                  onClick={() => { setPrompt(t.template); window.scrollTo({ top: 0, behavior: 'smooth' }) }}
                  className="ml-auto text-xs text-indigo-600 hover:underline"
                >
                  Load in Analyzer
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}

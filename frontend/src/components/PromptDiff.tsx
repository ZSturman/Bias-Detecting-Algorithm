interface PromptDiffProps {
  original: string;
  rewritten: string;
  explanation: string;
  biasFlags: string[];
  severity: string;
  confidence: number;
}

function severityBadge(severity: string) {
  const colors: Record<string, string> = {
    none: 'bg-green-100 text-green-700',
    low: 'bg-yellow-100 text-yellow-700',
    medium: 'bg-orange-100 text-orange-700',
    high: 'bg-red-100 text-red-700',
  };
  return (
    <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${colors[severity] || colors.none}`}>
      {severity.toUpperCase()}
    </span>
  );
}

export default function PromptDiff({ original, rewritten, explanation, biasFlags, severity, confidence }: PromptDiffProps) {
  const isChanged = original !== rewritten;

  return (
    <div className="space-y-4">
      {/* Header badges */}
      <div className="flex items-center gap-3">
        {severityBadge(severity)}
        <span className="text-xs text-gray-500">Confidence: {(confidence * 100).toFixed(0)}%</span>
      </div>

      {/* Bias flags */}
      {biasFlags.length > 0 && (
        <div className="space-y-1">
          <h4 className="text-sm font-semibold text-gray-700">Detected Bias Concerns</h4>
          <ul className="list-disc list-inside text-sm text-gray-600 space-y-0.5">
            {biasFlags.map((flag, i) => (
              <li key={i}>{flag}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Side-by-side */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <h4 className="text-sm font-semibold text-gray-500 mb-2">Original</h4>
          <div className={`p-4 rounded-lg text-sm font-mono whitespace-pre-wrap ${isChanged ? 'bg-red-50 border border-red-200' : 'bg-gray-50 border border-gray-200'}`}>
            {original}
          </div>
        </div>
        <div>
          <h4 className="text-sm font-semibold text-gray-500 mb-2">
            {isChanged ? 'Rewritten (Debiased)' : 'No Changes Needed'}
          </h4>
          <div className={`p-4 rounded-lg text-sm font-mono whitespace-pre-wrap ${isChanged ? 'bg-green-50 border border-green-200' : 'bg-gray-50 border border-gray-200'}`}>
            {rewritten}
          </div>
        </div>
      </div>

      {/* Explanation */}
      {explanation && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
          <h4 className="text-sm font-semibold text-blue-700 mb-1">Explanation</h4>
          <p className="text-sm text-blue-600">{explanation}</p>
        </div>
      )}
    </div>
  );
}

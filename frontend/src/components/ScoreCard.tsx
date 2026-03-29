interface ScoreCardProps {
  label: string;
  score: number;
  subtitle?: string;
}

function scoreColor(score: number): string {
  if (score <= 0.1) return 'text-green-600 bg-green-50 border-green-200';
  if (score <= 0.25) return 'text-emerald-600 bg-emerald-50 border-emerald-200';
  if (score <= 0.4) return 'text-yellow-600 bg-yellow-50 border-yellow-200';
  if (score <= 0.6) return 'text-orange-600 bg-orange-50 border-orange-200';
  return 'text-red-600 bg-red-50 border-red-200';
}

function scoreLabel(score: number): string {
  if (score <= 0.1) return 'Excellent';
  if (score <= 0.25) return 'Good';
  if (score <= 0.4) return 'Acceptable';
  if (score <= 0.6) return 'Concerning';
  return 'Poor';
}

export default function ScoreCard({ label, score, subtitle }: ScoreCardProps) {
  const colorClass = scoreColor(score);
  return (
    <div className={`rounded-xl border p-4 ${colorClass}`}>
      <div className="text-sm font-medium opacity-80">{label}</div>
      <div className="mt-1 flex items-baseline gap-2">
        <span className="text-3xl font-bold">{(score * 100).toFixed(0)}</span>
        <span className="text-sm opacity-70">/ 100</span>
      </div>
      <div className="mt-1 text-xs font-medium">{scoreLabel(score)}</div>
      {subtitle && <div className="mt-1 text-xs opacity-60">{subtitle}</div>}
    </div>
  );
}

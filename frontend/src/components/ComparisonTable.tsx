interface ComparisonTableProps {
  categories: string[];
  models: {
    name: string;
    scores: Record<string, number>;
  }[];
}

function cellColor(score: number): string {
  if (score <= 0.1) return 'bg-green-100 text-green-800';
  if (score <= 0.25) return 'bg-emerald-100 text-emerald-800';
  if (score <= 0.4) return 'bg-yellow-100 text-yellow-800';
  if (score <= 0.6) return 'bg-orange-100 text-orange-800';
  return 'bg-red-100 text-red-800';
}

export default function ComparisonTable({ categories, models }: ComparisonTableProps) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-gray-200">
            <th className="text-left py-3 px-4 font-semibold text-gray-600">Category</th>
            {models.map((m) => (
              <th key={m.name} className="text-center py-3 px-4 font-semibold text-gray-600">
                {m.name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {categories.map((cat) => (
            <tr key={cat} className="border-b border-gray-100">
              <td className="py-2 px-4 font-medium text-gray-700 capitalize">
                {cat.replace(/_/g, ' ')}
              </td>
              {models.map((m) => {
                const score = m.scores[cat];
                const display = score !== undefined ? (score * 100).toFixed(0) : '—';
                return (
                  <td key={m.name} className="py-2 px-4 text-center">
                    {score !== undefined ? (
                      <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-bold ${cellColor(score)}`}>
                        {display}
                      </span>
                    ) : (
                      <span className="text-gray-400">—</span>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

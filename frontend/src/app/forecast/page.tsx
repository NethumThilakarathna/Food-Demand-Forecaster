import { Suspense } from 'react'
import { fetchForecastAccuracy, fetchForecastResults } from '@/lib/api'
import StatCard from '@/components/StatCard'
import { SimpleLineChart } from '@/components/Charts'
import { Target, Zap, CheckCircle2 } from 'lucide-react'

interface ForecastRow {
  date: string
  restaurant: string
  item: string
  quantity_sold: number
  lgbm_prediction: number
  hybrid_prediction: number
  lgbm_error: number
  hybrid_error: number
  is_holiday: number
  holiday_name: string
}

async function ForecastContent() {
  const [accuracy, results] = await Promise.all([
    fetchForecastAccuracy().catch(() => null),
    fetchForecastResults().catch(() => ({ results: [] })),
  ])

  const rows: ForecastRow[] = results?.results ?? []

  // Build chart data — group by date, first 60
  const byDate = new Map<string, { actual: number; lgbm: number; hybrid: number; count: number }>()
  for (const r of rows) {
    const d = r.date.slice(0, 10)
    const cur = byDate.get(d) ?? { actual: 0, lgbm: 0, hybrid: 0, count: 0 }
    byDate.set(d, {
      actual: cur.actual + r.quantity_sold,
      lgbm:   cur.lgbm   + r.lgbm_prediction,
      hybrid: cur.hybrid + r.hybrid_prediction,
      count:  cur.count  + 1,
    })
  }

  const chartData = Array.from(byDate.entries())
    .sort((a, b) => a[0].localeCompare(b[0]))
    .slice(0, 60)
    .map(([date, v]) => ({
      date: date.slice(5),
      Actual: Math.round(v.actual),
      LightGBM: Math.round(v.lgbm),
      Hybrid: Math.round(v.hybrid),
    }))

  // Unique items for table filtering info
  const items = Array.from(new Set(rows.map(r => r.item))).slice(0, 5)

  return (
    <div className="p-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">AI Forecast Results</h1>
        <p className="text-sm text-gray-500 mt-0.5">
          LightGBM + Rule Engine hybrid forecast results on test period (Oct–Dec 2024)
        </p>
      </div>

      {/* Accuracy Cards */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="LightGBM MAPE"
          value={accuracy ? `${accuracy.lightgbm.mape}%` : '—'}
          sub="Mean Absolute % Error"
          icon={<Target size={18} />}
        />
        <StatCard
          title="LightGBM Accuracy"
          value={accuracy ? `${accuracy.lightgbm.accuracy}%` : '—'}
          sub="1 − MAPE"
          icon={<CheckCircle2 size={18} />}
          accent
        />
        <StatCard
          title="Hybrid MAPE"
          value={accuracy ? `${accuracy.hybrid.mape}%` : '—'}
          sub="With rule adjustments"
          icon={<Zap size={18} />}
        />
        <StatCard
          title="Hybrid Accuracy"
          value={accuracy ? `${accuracy.hybrid.accuracy}%` : '—'}
          sub="Best model"
          icon={<CheckCircle2 size={18} />}
          accent
        />
      </div>

      {/* Chart */}
      <div className="section-card">
        <h2 className="text-sm font-semibold text-gray-800 mb-1">
          Actual vs Predicted — Total Daily Demand
        </h2>
        <p className="text-xs text-gray-400 mb-4">Aggregated across all restaurants & items</p>
        {chartData.length > 0 ? (
          <SimpleLineChart
            data={chartData}
            xKey="date"
            lines={[
              { key: 'Actual',   color: '#6366f1', label: 'Actual' },
              { key: 'LightGBM', color: '#f97316', label: 'LightGBM' },
              { key: 'Hybrid',   color: '#10b981', label: 'Hybrid' },
            ]}
            height={300}
          />
        ) : (
          <div className="h-72 flex items-center justify-center text-gray-400 text-sm">
            No forecast data available
          </div>
        )}
      </div>

      {/* Table Preview */}
      <div className="section-card">
        <h2 className="text-sm font-semibold text-gray-800 mb-4">
          Forecast Detail — Sample Rows
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-gray-100">
                {['Date','Restaurant','Item','Actual','LightGBM','Hybrid','LGB Error','Hybrid Error','Holiday'].map(h => (
                  <th key={h} className="text-left text-gray-400 font-medium pb-3 pr-4 whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.slice(0, 30).map((r, i) => (
                <tr key={i} className="border-b border-gray-50 hover:bg-orange-50 transition-colors">
                  <td className="py-2.5 pr-4 text-gray-600 whitespace-nowrap">{r.date.slice(0, 10)}</td>
                  <td className="py-2.5 pr-4 font-medium text-gray-800 whitespace-nowrap">{r.restaurant}</td>
                  <td className="py-2.5 pr-4 text-gray-600 whitespace-nowrap">{r.item}</td>
                  <td className="py-2.5 pr-4 font-semibold text-gray-800">{r.quantity_sold}</td>
                  <td className="py-2.5 pr-4 text-orange-600 font-medium">{Math.round(r.lgbm_prediction)}</td>
                  <td className="py-2.5 pr-4 text-green-600 font-medium">{Math.round(r.hybrid_prediction)}</td>
                  <td className="py-2.5 pr-4 text-gray-500">{Number(r.lgbm_error).toFixed(1)}</td>
                  <td className="py-2.5 pr-4 text-gray-500">{Number(r.hybrid_error).toFixed(1)}</td>
                  <td className="py-2.5 pr-4">
                    {r.is_holiday ? (
                      <span className="badge-orange">{r.holiday_name || 'Holiday'}</span>
                    ) : (
                      <span className="text-gray-300">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {rows.length > 30 && (
            <p className="text-xs text-gray-400 mt-3">{rows.length - 30} more rows not shown</p>
          )}
        </div>
      </div>

      {/* Items covered */}
      {items.length > 0 && (
        <div className="section-card">
          <h2 className="text-sm font-semibold text-gray-800 mb-3">Items in Forecast</h2>
          <div className="flex flex-wrap gap-2">
            {Array.from(new Set(rows.map((r: ForecastRow) => r.item))).map((item: string) => (
              <span key={item} className="badge-orange">{item}</span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default function ForecastPage() {
  return (
    <Suspense
      fallback={
        <div className="p-8 space-y-6 animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-48" />
          <div className="grid grid-cols-4 gap-4">
            {[...Array(4)].map((_, i) => <div key={i} className="h-28 bg-gray-200 rounded-2xl" />)}
          </div>
          <div className="h-80 bg-gray-200 rounded-2xl" />
        </div>
      }
    >
      <ForecastContent />
    </Suspense>
  )
}

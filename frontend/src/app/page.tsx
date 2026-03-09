import { Suspense } from 'react'
import { fetchSummary, fetchWeeklyPattern, fetchDailySales } from '@/lib/api'
import StatCard from '@/components/StatCard'
import { SimpleAreaChart, SimpleBarChart } from '@/components/Charts'
import {
  Users,
  UtensilsCrossed,
  TrendingUp,
  CalendarDays,
  Sparkles,
} from 'lucide-react'

async function DashboardContent() {
  const [summary, weekly, daily] = await Promise.all([
    fetchSummary().catch(() => null),
    fetchWeeklyPattern().catch(() => null),
    fetchDailySales().catch(() => null),
  ])

  const dailyData: Record<string, unknown>[] = (daily?.daily_sales ?? [])
    .slice(-60)
    .map((d: Record<string, unknown>) => ({
      date: String(d.date).slice(5),
      qty: d.total_qty,
    }))

  const weeklyData: Record<string, unknown>[] = (weekly?.weekly_pattern ?? []).map(
    (d: Record<string, unknown>) => ({
      day: d.day_name,
      avg: Number(d.quantity_sold).toFixed(1),
    })
  )

  const formatter = new Intl.NumberFormat('en-LK')

  return (
    <div className="p-8 space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-sm text-gray-500 mt-0.5">
          AI-Driven Demand Forecasting — Sri Lankan Restaurants
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Restaurants"
          value={summary?.restaurants ?? '—'}
          sub="Active locations"
          icon={<Users size={18} />}
        />
        <StatCard
          title="Menu Items"
          value={summary?.menu_items ?? '—'}
          sub="Tracked dishes"
          icon={<UtensilsCrossed size={18} />}
        />
        <StatCard
          title="Avg Daily Sales"
          value={summary ? Number(summary.avg_daily_sales).toFixed(1) : '—'}
          sub="Units per item/day"
          icon={<TrendingUp size={18} />}
          accent
        />
        <StatCard
          title="Holiday Sales Boost"
          value={summary ? `+${summary.holiday_boost_pct}%` : '—'}
          sub="vs normal days"
          icon={<CalendarDays size={18} />}
        />
      </div>

      {/* Revenue KPI */}
      {summary && (
        <div className="section-card flex items-center gap-6">
          <div className="flex-1">
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">
              Total Revenue (Historical)
            </p>
            <p className="text-3xl font-bold text-orange-500 mt-1">
              LKR {formatter.format(Math.round(summary.total_revenue_lkr))}
            </p>
            <p className="text-xs text-gray-400 mt-1">
              {summary.date_from} → {summary.date_to} &nbsp;·&nbsp;{' '}
              {formatter.format(summary.total_records)} records
            </p>
          </div>
          <div className="w-10 h-10 rounded-2xl bg-orange-500 flex items-center justify-center flex-shrink-0">
            <Sparkles size={20} className="text-white" />
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Daily Sales Chart */}
        <div className="section-card xl:col-span-2">
          <h2 className="text-sm font-semibold text-gray-800 mb-4">
            Daily Sales Volume — Last 60 Days
          </h2>
          {dailyData.length > 0 ? (
            <SimpleAreaChart data={dailyData} xKey="date" yKey="qty" />
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-400 text-sm">
              No data available
            </div>
          )}
        </div>

        {/* Weekly Pattern */}
        <div className="section-card">
          <h2 className="text-sm font-semibold text-gray-800 mb-4">
            Avg Sales by Day of Week
          </h2>
          {weeklyData.length > 0 ? (
            <SimpleBarChart
              data={weeklyData}
              xKey="day"
              bars={[{ key: 'avg', color: '#f97316', label: 'Avg Qty' }]}
            />
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-400 text-sm">
              No data available
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default function DashboardPage() {
  return (
    <Suspense
      fallback={
        <div className="p-8 space-y-8 animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-48" />
          <div className="grid grid-cols-4 gap-4">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-28 bg-gray-200 rounded-2xl" />
            ))}
          </div>
          <div className="h-72 bg-gray-200 rounded-2xl" />
        </div>
      }
    >
      <DashboardContent />
    </Suspense>
  )
}

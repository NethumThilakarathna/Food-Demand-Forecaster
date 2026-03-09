import { Suspense } from 'react'
import { fetchModelInfo } from '@/lib/api'
import { Cpu, Tag, Calendar, CheckCircle2 } from 'lucide-react'

async function ModelContent() {
  const info = await fetchModelInfo().catch(() => null)

  if (!info) {
    return (
      <div className="p-8">
        <div className="section-card flex items-center gap-3 border-red-200 bg-red-50">
          <p className="text-sm text-red-600">Could not load model info. Make sure the API server is running.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="p-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Model Info</h1>
        <p className="text-sm text-gray-500 mt-0.5">LightGBM model details, features, and performance</p>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        {[
          { label: 'Model', value: info.model, icon: <Cpu size={16} /> },
          { label: 'Target', value: info.target, icon: <Tag size={16} /> },
          { label: 'Total Features', value: info.features?.length ?? '—', icon: <CheckCircle2 size={16} /> },
          { label: 'Train Period', value: info.train_period, icon: <Calendar size={16} /> },
        ].map(k => (
          <div key={k.label} className="stat-card">
            <div className="flex items-center gap-2 text-gray-400 mb-2">
              {k.icon}
              <p className="text-xs font-medium uppercase tracking-wider">{k.label}</p>
            </div>
            <p className="font-semibold text-gray-800 text-sm">{String(k.value)}</p>
          </div>
        ))}
      </div>

      {/* Metrics */}
      <div className="section-card">
        <h2 className="text-sm font-semibold text-gray-800 mb-4">Performance Metrics</h2>
        <div className="grid grid-cols-2 xl:grid-cols-3 gap-4">
          {[
            { label: 'MAE (Test)',       value: info.mae,           color: 'text-orange-500', desc: 'Mean Absolute Error' },
            { label: 'RMSE (Test)',      value: info.rmse,          color: 'text-orange-500', desc: 'Root Mean Squared Error' },
            { label: 'MAPE (Test)',      value: `${info.mape}%`,    color: 'text-orange-500', desc: 'Mean Absolute % Error' },
            { label: 'Baseline MAE',     value: info.baseline_mae,  color: 'text-gray-600',   desc: 'Naive lag_7 baseline' },
            { label: 'CV MAE Mean',      value: info.cv_mae_mean,   color: 'text-green-600',  desc: '5-fold cross-validation' },
            { label: 'CV MAPE Mean',     value: `${info.cv_mape_mean}%`, color: 'text-green-600', desc: '5-fold cross-validation' },
          ].map(m => (
            <div key={m.label} className="rounded-xl border border-gray-100 p-4">
              <p className="text-xs text-gray-400 mb-1">{m.label}</p>
              <p className={`text-2xl font-bold ${m.color}`}>{m.value}</p>
              <p className="text-[10px] text-gray-300 mt-0.5">{m.desc}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Improvement */}
      {info.mae && info.baseline_mae && (
        <div className="section-card border-orange-200 bg-orange-50">
          <p className="text-sm font-medium text-orange-700">
            LightGBM improves over the naive baseline by&nbsp;
            <strong className="text-orange-600">
              {(((info.baseline_mae - info.mae) / info.baseline_mae) * 100).toFixed(1)}%
            </strong>
            &nbsp;on MAE.
          </p>
        </div>
      )}

      {/* Features */}
      {info.features?.length > 0 && (
        <div className="section-card">
          <h2 className="text-sm font-semibold text-gray-800 mb-3">
            Feature List ({info.features.length} features)
          </h2>
          <div className="flex flex-wrap gap-2">
            {info.features.map((f: string) => (
              <span key={f} className="inline-flex items-center px-3 py-1 rounded-lg text-xs font-medium bg-gray-100 text-gray-600 hover:bg-orange-100 hover:text-orange-700 transition-colors">
                {f}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default function ModelPage() {
  return (
    <Suspense
      fallback={
        <div className="p-8 space-y-6 animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-36" />
          <div className="grid grid-cols-4 gap-4">
            {[...Array(4)].map((_, i) => <div key={i} className="h-24 bg-gray-200 rounded-2xl" />)}
          </div>
          <div className="h-48 bg-gray-200 rounded-2xl" />
        </div>
      }
    >
      <ModelContent />
    </Suspense>
  )
}

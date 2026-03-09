import { ReactNode } from 'react'
import clsx from 'clsx'

interface StatCardProps {
  title: string
  value: string | number
  sub?: string
  icon?: ReactNode
  trend?: { value: string; up: boolean }
  accent?: boolean
}

export default function StatCard({ title, value, sub, icon, trend, accent }: StatCardProps) {
  return (
    <div className={clsx('stat-card', accent && 'border-orange-200 bg-orange-50')}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">{title}</p>
          <p className={clsx('mt-1.5 text-2xl font-bold', accent ? 'text-orange-600' : 'text-gray-900')}>
            {value}
          </p>
          {sub && <p className="text-xs text-gray-400 mt-0.5">{sub}</p>}
          {trend && (
            <p className={clsx('text-xs font-medium mt-2', trend.up ? 'text-green-600' : 'text-red-500')}>
              {trend.up ? '↑' : '↓'} {trend.value}
            </p>
          )}
        </div>
        {icon && (
          <div className={clsx(
            'w-10 h-10 rounded-xl flex items-center justify-center',
            accent ? 'bg-orange-100 text-orange-500' : 'bg-gray-100 text-gray-500'
          )}>
            {icon}
          </div>
        )}
      </div>
    </div>
  )
}

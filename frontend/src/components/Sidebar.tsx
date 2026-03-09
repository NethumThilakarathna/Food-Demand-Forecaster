'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import {
  LayoutDashboard,
  TrendingUp,
  BarChart3,
  Cpu,
  ChefHat,
  Sparkles,
  Bot,
} from 'lucide-react'
import clsx from 'clsx'

const navItems = [
  { href: '/',           label: 'Dashboard',   icon: LayoutDashboard },
  { href: '/forecast',   label: 'AI Forecast',  icon: Sparkles },
  { href: '/predict',    label: 'Predict',      icon: TrendingUp },
  { href: '/analytics',  label: 'Analytics',    icon: BarChart3 },
  { href: '/model',      label: 'Model Info',   icon: Cpu },
  { href: '/ai',         label: 'AI Assistant', icon: Bot },
]

export default function Sidebar() {
  const pathname = usePathname()

  return (
    <aside className="fixed left-0 top-0 h-screen w-60 bg-white border-r border-gray-100 flex flex-col z-40">
      {/* Logo */}
      <div className="px-6 py-5 border-b border-gray-100">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 bg-orange-500 rounded-lg flex items-center justify-center">
            <ChefHat size={18} className="text-white" />
          </div>
          <div>
            <p className="font-bold text-gray-900 text-sm leading-tight">ForestAI</p>
            <p className="text-[10px] text-gray-400 leading-tight">Demand Forecasting</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
        <p className="text-[10px] font-semibold text-gray-400 uppercase tracking-wider px-4 pb-2">
          Main Menu
        </p>
        {navItems.map(({ href, label, icon: Icon }) => {
          const active = pathname === href
          return (
            <Link
              key={href}
              href={href}
              className={clsx(active ? 'nav-link-active' : 'nav-link')}
            >
              <Icon size={16} />
              {label}
            </Link>
          )
        })}
      </nav>

      {/* Footer */}
      <div className="px-4 py-4 border-t border-gray-100">
        <div className="flex items-center gap-3 px-2">
          <div className="w-7 h-7 rounded-full bg-orange-100 flex items-center justify-center">
            <span className="text-orange-600 text-xs font-bold">SR</span>
          </div>
          <div>
            <p className="text-xs font-medium text-gray-800">Sri Lankan Cuisine</p>
            <p className="text-[10px] text-gray-400">Restaurant Chain</p>
          </div>
        </div>
      </div>
    </aside>
  )
}

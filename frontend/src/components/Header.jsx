import { Link, useLocation } from 'react-router-dom'

export default function Header() {
  const location = useLocation()
  const isOmoda = location.pathname === '/omoda'

  return (
    <header className="header-bg border-b border-slate-800 px-6 py-3 fixed w-full top-0 z-50">
      <div className="max-w-7xl mx-auto flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Link
            to="/"
            className={`flex items-center gap-3 px-4 py-2 rounded-xl transition-all duration-200 ${
              !isOmoda
                ? 'bg-white/15 border border-indigo-400/40 shadow-lg'
                : 'hover:bg-white/10 border border-transparent'
            }`}
          >
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-lg shadow-indigo-500/30">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <div className="text-left">
              <span className="text-base font-bold text-white flex items-center gap-2">
                ScannerTTB
                <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-white/10 text-indigo-300 border border-indigo-400/30">BETA</span>
              </span>
              <p className="text-[11px] text-slate-400">Bill For Collection</p>
            </div>
          </Link>
          <Link
            to="/omoda"
            className={`flex items-center gap-3 px-4 py-2 rounded-xl transition-all duration-200 ${
              isOmoda
                ? 'bg-white/15 border border-emerald-400/40 shadow-lg'
                : 'hover:bg-white/10 border border-transparent'
            }`}
          >
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center shadow-lg shadow-emerald-500/30">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <div className="text-left">
              <span className="text-base font-bold text-white">OMODA</span>
              <p className="text-[11px] text-slate-400">Tax Invoice Scanner</p>
            </div>
          </Link>
        </div>
        <div className="flex items-center gap-2 text-xs font-medium bg-slate-800/50 px-3 py-1.5 rounded-full border border-slate-700/50">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
          </span>
          <span className="text-slate-300">Powered by <span className="text-emerald-400">Typhoon AI</span></span>
          <svg className="w-3 h-3 text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
          </svg>
        </div>
      </div>
    </header>
  )
}

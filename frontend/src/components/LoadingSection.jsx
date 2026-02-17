export default function LoadingSection({ step, percent, status }) {
  const steps = [
    { n: 1, label: 'อัปโหลด', icon: 'M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4 4m0 0l-4-4m4 4V4' },
    { n: 2, label: 'อ่านไฟล์', icon: 'M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z' },
    { n: 3, label: 'วิเคราะห์', icon: 'M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z' },
    { n: 4, label: 'ตรวจสอบ', icon: 'M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z' },
  ]

  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center max-w-5xl mx-auto px-6 w-full">
      <div className="w-full max-w-4xl mb-20">
        <div className="flex justify-between items-center relative">
          {steps.map((s, i) => {
            const isCompleted = step > s.n
            const isActive = step === s.n
            return (
              <div key={s.n} className="flex flex-col items-center flex-1 relative z-10">
                <div
                  className={`w-12 h-12 rounded-full flex items-center justify-center border-2 transition-all ${
                    isCompleted
                      ? 'border-emerald-500 bg-emerald-50'
                      : isActive
                        ? 'border-indigo-500 ring-4 ring-indigo-100 bg-white'
                        : 'border-slate-200 bg-white'
                  }`}
                >
                  {isCompleted ? (
                    <svg className="w-6 h-6 text-emerald-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" />
                    </svg>
                  ) : (
                    <svg
                      className={`w-6 h-6 ${isActive ? 'text-indigo-500' : 'text-slate-400'}`}
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d={s.icon} />
                    </svg>
                  )}
                </div>
                <span className={`mt-2 text-xs font-medium ${isActive ? 'text-indigo-700' : 'text-slate-500'}`}>
                  {s.label}
                </span>
                <span className={`text-[10px] mt-0.5 ${isActive ? 'text-indigo-500' : 'opacity-0'}`}>
                  {isActive ? status : ''}
                </span>
              </div>
            )
          })}
          <div className="absolute top-6 left-0 right-0 h-0.5 bg-slate-200 -z-0" />
          <div
            className="absolute top-6 left-0 h-0.5 bg-indigo-500 transition-all duration-500 -z-0"
            style={{ width: `${((step - 0.5) / 4) * 100}%` }}
          />
        </div>
      </div>

      <div className="text-center">
        <div className="text-6xl font-black text-indigo-600 mb-4">{percent}%</div>
        <p className="text-slate-600 font-medium">{status}</p>
        <div className="mt-8 w-64 h-2 bg-slate-200 rounded-full overflow-hidden mx-auto">
          <div
            className="h-full bg-gradient-to-r from-indigo-500 to-purple-500 transition-all duration-500 rounded-full"
            style={{ width: `${percent}%` }}
          />
        </div>
      </div>
    </div>
  )
}

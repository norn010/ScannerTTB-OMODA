import { useState, useMemo } from 'react'

const formatCurrency = (val) => {
  if (val == null || val === '') return '-'
  const str = String(val).replace(/,/g, '')
  const num = parseFloat(str)
  if (isNaN(num)) return val
  return num.toLocaleString('th-TH', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

export default function TTBResults({ data }) {
  const [activeTab, setActiveTab] = useState('overview')
  const [search, setSearch] = useState('')
  const [pageFilter, setPageFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')

  const analysis = data?.analysis || {}
  const billInfo = analysis.bill_info || {}
  const summary = analysis.summary || {}
  const items = analysis.items || []
  const verification = analysis.verification || {}

  const filteredItems = useMemo(() => {
    return items.filter((item) => {
      if (search && !String(item.chassis_number || '').toLowerCase().includes(search.toLowerCase())) return false
      if (pageFilter !== 'all' && item.page_number != pageFilter) return false
      if (statusFilter !== 'all' && item.status !== statusFilter) return false
      return true
    })
  }, [items, search, pageFilter, statusFilter])

  const pages = useMemo(() => [...new Set(items.map((i) => i.page_number))].sort((a, b) => a - b), [items])
  const completeness = parseFloat(String(verification.data_completeness || '0').replace('%', ''))
  const circumference = 2 * Math.PI * 88
  const strokeOffset = circumference - (completeness / 100) * circumference

  const tabs = [
    { id: 'overview', label: 'ภาพรวม' },
    { id: 'details', label: 'รายละเอียด' },
    { id: 'verification', label: 'ตรวจสอบ' },
  ]

  const itemsByPage = useMemo(() => {
    const byPage = {}
    filteredItems.forEach((item) => {
      const p = item.page_number || 1
      if (!byPage[p]) byPage[p] = []
      byPage[p].push(item)
    })
    return Object.entries(byPage).sort(([a], [b]) => a - b)
  }, [filteredItems])

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-2 bg-white p-2 rounded-2xl border border-slate-200 shadow-sm">
        {tabs.map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            className={`flex-1 py-3 px-4 rounded-xl text-sm font-semibold transition-all ${
              activeTab === t.id
                ? 'bg-indigo-50 border border-indigo-100 text-indigo-600 shadow-sm'
                : 'text-slate-500 hover:bg-slate-50 border border-transparent'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === 'overview' && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
            <Card label="เลขที่ Bill" value={billInfo.bill_number} />
            <Card label="วันที่" value={billInfo.date} />
            <Card label="จำนวนรายการ" value={summary.total_items} />
            <Card label="ยอดรวม (คำนวณ)" value={formatCurrency(summary.calculated_total || summary.total_amount)} />
            <Card
              label="หน้าที่ประมวลผล"
              value={`${summary.pages_processed ?? data?.pages_processed ?? '-'} / ${summary.total_pdf_pages ?? data?.total_pages ?? '-'}`}
            />
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <div className="card-white rounded-2xl border border-slate-200 shadow-lg overflow-hidden">
              <div className="h-2 bg-gradient-to-r from-indigo-500 to-purple-500" />
              <div className="p-8">
                <h3 className="text-xl font-bold text-slate-800 mb-4">ข้อมูลลูกค้า</h3>
                <div className="space-y-4">
                  <div><span className="text-slate-500 text-xs block mb-1">ชื่อลูกค้า</span><p className="text-slate-900">{billInfo.customer_name || '-'}</p></div>
                  <div><span className="text-slate-500 text-xs block mb-1">ที่อยู่</span><p className="text-slate-800 text-sm">{billInfo.address || '-'}</p></div>
                  <div><span className="text-slate-500 text-xs block mb-1">Credit Line No.</span><p className="text-indigo-900 font-mono font-bold">{billInfo.credit_line_no || '-'}</p></div>
                </div>
              </div>
            </div>
            <div className="card-white rounded-2xl border border-slate-200 shadow-lg overflow-hidden">
              <div className="h-2 bg-gradient-to-r from-emerald-400 to-teal-500" />
              <div className="p-8">
                <h3 className="text-xl font-bold text-slate-800 mb-4">ข้อมูลอ้างอิง</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div><span className="text-slate-500 text-xs block mb-1">Ref 1</span><p className="text-slate-900 font-mono truncate">{billInfo.ref1 || '-'}</p></div>
                  <div><span className="text-slate-500 text-xs block mb-1">Ref 2</span><p className="text-slate-900 font-mono truncate">{billInfo.ref2 || '-'}</p></div>
                </div>
                <div className="mt-4 grid grid-cols-2 gap-4">
                  <div className="bg-red-50 rounded-xl p-4 text-center"><p className="text-red-500 text-3xl font-black">{summary.closed_items || '0'}</p><p className="text-red-400 text-xs font-semibold uppercase">Closed</p></div>
                  <div className="bg-emerald-50 rounded-xl p-4 text-center"><p className="text-emerald-500 text-3xl font-black">{summary.active_items || '0'}</p><p className="text-emerald-400 text-xs font-semibold uppercase">Active</p></div>
                </div>
              </div>
            </div>
          </div>
        </>
      )}

      {activeTab === 'details' && (
        <div className="card-white rounded-2xl overflow-hidden border border-slate-200 shadow-lg">
          <div className="p-6 border-b border-slate-100 flex flex-wrap items-center justify-between gap-4 bg-slate-50/50">
            <h3 className="font-bold text-slate-800 text-lg">รายการทั้งหมด</h3>
            <div className="flex flex-wrap gap-3">
              <input
                type="text"
                placeholder="ค้นหาเลขตัวถัง..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 w-64"
              />
              <select
                value={pageFilter}
                onChange={(e) => setPageFilter(e.target.value)}
                className="border border-slate-200 bg-white rounded-xl px-4 py-2 text-sm"
              >
                <option value="all">ทุกหน้า</option>
                {pages.map((p) => (
                  <option key={p} value={p}>หน้าที่ {p}</option>
                ))}
              </select>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="border border-slate-200 bg-white rounded-xl px-4 py-2 text-sm"
              >
                <option value="all">ทุกสถานะ</option>
                <option value="Closed">Closed</option>
                <option value="Active">Active</option>
              </select>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="modern-table">
              <thead>
                <tr>
                  <th>เลขตัวถัง</th>
                  <th>สถานะ</th>
                  <th>ระยะเวลา</th>
                  <th>วัน</th>
                  <th>อัตราดอกเบี้ย</th>
                  <th>เงินต้น</th>
                  <th>ยอดชำระ</th>
                  <th>หน้า</th>
                </tr>
              </thead>
              <tbody>
                {filteredItems.map((item, i) => (
                  <tr key={i}>
                    <td className="font-mono">{item.chassis_number}</td>
                    <td><span className={item.status === 'Closed' ? 'status-closed' : 'status-active'}>{item.status}</span></td>
                    <td>{item.period}</td>
                    <td>{item.days}</td>
                    <td>{item.interest_rate}</td>
                    <td>{item.principal}</td>
                    <td>{formatCurrency(item.amount_due)}</td>
                    <td>{item.page_number}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="px-6 py-4 border-t border-slate-100 text-sm text-slate-500">
            แสดง {filteredItems.length} รายการ
          </div>
        </div>
      )}

      {activeTab === 'verification' && (
        <div className="card-white p-8 rounded-2xl border border-slate-200 shadow-lg">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 items-center">
            <div className="text-center flex justify-center">
              <div className="relative inline-block">
                <svg className="w-48 h-48 transform -rotate-90">
                  <circle cx="96" cy="96" r="88" stroke="#f1f5f9" strokeWidth="12" fill="none" />
                  <circle
                    cx="96"
                    cy="96"
                    r="88"
                    stroke="currentColor"
                    strokeWidth="12"
                    fill="none"
                    strokeDasharray={circumference}
                    strokeDashoffset={strokeOffset}
                    className="text-indigo-600 transition-all duration-1000 ease-out"
                  />
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center">
                  <span className="text-5xl font-black text-slate-800">{completeness}%</span>
                  <span className="text-sm font-medium text-slate-400 uppercase tracking-widest mt-1">Completeness</span>
                </div>
              </div>
            </div>
            <div className="md:col-span-2 space-y-6">
              <h3 className="text-xl font-bold text-slate-800">ผลการตรวจสอบเอกสาร</h3>
              <div className="bg-indigo-50/50 rounded-xl p-5 border border-indigo-100">
                <h4 className="font-semibold text-indigo-900 mb-2">หมายเหตุ</h4>
                <p className="text-indigo-800/80 text-sm">{verification.notes || 'ไม่มีหมายเหตุ'}</p>
              </div>
              {verification.issues_found?.length > 0 && (
                <div className="space-y-2">
                  <h4 className="font-semibold text-slate-700">รายการที่พบ (Issues)</h4>
                  {verification.issues_found.map((issue, i) => (
                    <div key={i} className="flex items-start gap-2 bg-yellow-500/10 rounded-lg p-3">
                      <span className="text-yellow-400">!</span>
                      <span className="text-sm">{issue}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function Card({ label, value }) {
  return (
    <div className="card-white rounded-xl p-4 border border-slate-200 shadow-sm">
      <p className="text-slate-600 text-xs font-semibold mb-1 uppercase tracking-wide">{label}</p>
      <p className="text-lg font-bold text-slate-900 break-all">{value ?? '-'}</p>
    </div>
  )
}

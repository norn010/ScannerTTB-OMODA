import { useState } from 'react'
import TTBResults from './results/TTBResults'
import OMODAResults from './results/OMODAResults'
import { importDbApi, importOmodaDbApi } from '../api/scanner'

export default function ResultsSection({
  data,
  scanMode,
  onReset,
}) {
  const [importing, setImporting] = useState(false)
  const isOmoda = scanMode === 'omoda' || (data?.analysis?.tax_invoice_rows?.length > 0)
  const showImportTtb = !isOmoda && data?.analysis?.bill_info
  const showImportOmoda = isOmoda && (data?.analysis?.tax_invoice_rows?.length ?? 0) > 0

  const handleImport = async () => {
    if (!data?.analysis) return
    setImporting(true)
    try {
      if (isOmoda) {
        const res = await importOmodaDbApi(data)
        if (res.success) alert(`นำเข้า ExcelOmodaDB สำเร็จ ${res.rows_inserted} รายการ`)
        else alert(res.detail || 'เกิดข้อผิดพลาด')
      } else {
        const res = await importDbApi(data)
        if (res.success) alert(`นำเข้าฐานข้อมูลสำเร็จ Bill ID: ${res.bill_id}`)
        else alert(res.detail || 'เกิดข้อผิดพลาด')
      }
    } catch (err) {
      alert(err.message || 'เกิดข้อผิดพลาด')
    } finally {
      setImporting(false)
    }
  }

  return (
    <div className="space-y-6 fade-in">
      <div className="flex flex-wrap items-center gap-2 bg-white p-2 rounded-2xl border border-slate-200 shadow-sm sticky top-20 z-20">
        {(showImportTtb || showImportOmoda) && (
          <button
            onClick={handleImport}
            disabled={importing}
            className="px-4 py-2.5 rounded-xl border border-indigo-100 bg-indigo-600 text-sm font-medium text-white hover:bg-indigo-700 flex items-center gap-2 disabled:opacity-50"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4" />
            </svg>
            {importing ? 'กำลังนำเข้า...' : 'Import Database'}
          </button>
        )}
        <button
          onClick={onReset}
          className="px-4 py-2.5 rounded-xl border border-red-100 bg-red-50 text-sm font-medium text-red-600 hover:bg-red-100 flex items-center gap-2"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          สแกนใหม่
        </button>
      </div>

      {isOmoda ? (
        <OMODAResults data={data} />
      ) : (
        <TTBResults data={data} />
      )}
    </div>
  )
}

export default function OMODAResults({ data }) {
  const rows = data?.analysis?.tax_invoice_rows || []
  const elapsed = data?.elapsed_seconds ?? '-'
  const filesCount = data?.analysis?.summary?.files_processed ?? data?.files_count ?? 1

  if (rows.length === 0) {
    return (
      <div className="card-white rounded-xl overflow-hidden border border-slate-200 shadow-sm p-8 text-center text-slate-500">
        ไม่พบข้อมูล Tax Invoice ในเอกสาร
      </div>
    )
  }

  const headers = Object.keys(rows[0])

  return (
    <div className="card-white rounded-xl overflow-hidden border border-slate-200 shadow-sm">
      <div className="px-6 py-4 bg-slate-50 border-b border-slate-200">
        <h3 className="font-bold text-slate-800">ผลการสแกน OMODA Tax Invoice</h3>
        <p className="text-sm text-slate-500 mt-1">
          พบ {rows.length} รายการ{filesCount > 1 ? ` จาก ${filesCount} ไฟล์` : ''} (ใช้เวลา {elapsed} วินาที)
        </p>
      </div>
      <div className="overflow-x-auto">
        <table className="modern-table">
          <thead>
            <tr>
              {headers.map((h) => (
                <th key={h} className="text-left px-4 py-3 text-xs font-semibold text-slate-600 uppercase">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i}>
                {headers.map((h) => (
                  <td key={h} className="px-4 py-3 text-slate-700">
                    {row[h] || '-'}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

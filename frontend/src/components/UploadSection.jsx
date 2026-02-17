import { useCallback } from 'react'

const DocIcon = () => (
  <svg className="w-10 h-10 text-indigo-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
  </svg>
)

export default function UploadSection({ scanMode, selectedFiles, onFileSelect, onClearFile, onPasswordChange, onMaxPagesChange, onPagesChange, showPasswordSection, passwordError, pdfPassword, maxPages, pagesRaw, onScan, onShowPassword }) {
  const files = Array.isArray(selectedFiles) ? selectedFiles : (selectedFiles ? [selectedFiles] : [])
  const hasFiles = files.length > 0
  const allowMultiple = scanMode === 'omoda'

  const formatSize = (bytes) => {
    if (!bytes || bytes === 0) return ''
    const kb = bytes / 1024
    return kb >= 1024 ? `${(kb / 1024).toFixed(1)} MB` : `${kb.toFixed(1)} KB`
  }

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    const dropped = Array.from(e.dataTransfer?.files || []).filter((f) => f.type === 'application/pdf')
    if (dropped.length) onFileSelect(allowMultiple ? dropped : [dropped[0]])
  }, [onFileSelect, allowMultiple])

  const handleDragOver = useCallback((e) => e.preventDefault(), [])

  return (
    <div className="min-h-[75vh] flex flex-col justify-center items-center">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 lg:gap-24 items-center w-full">
        <div className="text-left space-y-8 order-2 lg:order-1 relative z-10 animate-fade-in-up">
          <div className="hero-badge inline-flex items-center px-4 py-2 rounded-full bg-white border border-indigo-100 shadow-sm">
            <span className="h-2 w-2 rounded-full bg-indigo-500 mr-2" />
            พร้อมใช้งานระบบ AI รุ่นใหม่ล่าสุด
          </div>
          <h2 className="text-4xl lg:text-6xl font-bold text-slate-900 tracking-tight leading-tight">
            อัปโหลดเอกสาร <br />
            <span className="text-gradient-hero">
              {scanMode === 'omoda' ? 'OMODA Tax Invoice' : 'Bill For Collection'}
            </span>
          </h2>
          <p className="text-slate-500 text-lg lg:text-xl font-light leading-relaxed max-w-lg">
            {scanMode === 'omoda'
              ? 'สแกนใบกำกับภาษี OMODA ด้วย Typhoon OCR AI'
              : 'ระบบอัจฉริยะที่จะช่วยวิเคราะห์และตรวจสอบความถูกต้องของเอกสารเงินกู้ ด้วยเทคโนโลยี Typhoon AI ที่แม่นยำที่สุด'}
          </p>
          <div className="flex items-center gap-8 pt-8 border-t border-slate-200/60 max-w-lg mt-8">
            <div>
              <h4 className="font-bold text-slate-800 text-2xl lg:text-3xl">99.8%</h4>
              <p className="text-sm text-slate-500 font-medium mt-1">Accuracy</p>
            </div>
            <div className="h-10 w-px bg-slate-200" />
            <div>
              <h4 className="font-bold text-slate-800 text-2xl lg:text-3xl">&lt; 3s</h4>
              <p className="text-sm text-slate-500 font-medium mt-1">Speed/Page</p>
            </div>
            <div className="h-10 w-px bg-slate-200" />
            <div>
              <h4 className="font-bold text-emerald-600 text-2xl lg:text-3xl">Secure</h4>
              <p className="text-sm text-slate-500 font-medium mt-1">Enterprise</p>
            </div>
          </div>
        </div>

        <div className="relative order-1 lg:order-2">
          <div
            className="card-white p-10 text-center cursor-pointer upload-zone relative overflow-hidden shadow-2xl shadow-indigo-100/40 border border-white/60 backdrop-blur-sm transition-all"
            onClick={() => document.getElementById('fileInput').click()}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
          >
            <input
              id="fileInput"
              type="file"
              accept=".pdf"
              multiple={allowMultiple}
              className="hidden"
              onChange={(e) => {
                const selected = Array.from(e.target.files || [])
                if (allowMultiple) {
                  onFileSelect(selected)
                } else {
                  onFileSelect(selected.length ? [selected[0]] : [])
                }
                e.target.value = ''
              }}
            />
            <div className="mb-6 relative z-10">
              <div className="w-24 h-24 mx-auto bg-gradient-to-br from-indigo-50 to-white rounded-3xl flex items-center justify-center shadow-xl shadow-indigo-100 border border-indigo-50">
                <DocIcon />
                <div className="absolute -top-2 -right-2 bg-indigo-600 rounded-lg p-1.5 shadow-lg">
                  <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M12 4v16m8-8H4" />
                  </svg>
                </div>
              </div>
            </div>
            <div className="relative z-10">
              <p className="text-xl font-semibold text-slate-700 mb-2">
                {hasFiles ? (
                  <>
                    {files.length === 1 ? (
                      <span className="text-slate-900">{files[0].name}</span>
                    ) : (
                      <span className="text-slate-900">{files.length} ไฟล์ PDF</span>
                    )}
                    <span className="text-xs text-indigo-500 uppercase tracking-wider block mt-2">พร้อมสแกน</span>
                    <span className="text-xs text-slate-400 bg-slate-100 px-2 py-0.5 rounded-full inline-block mt-1">
                      {files.length === 1 ? formatSize(files[0].size) : `รวม ${formatSize(files.reduce((s, f) => s + (f.size || 0), 0))}`}
                    </span>
                  </>
                ) : (
                  <>
                    <span className="text-slate-900">ลากไฟล์มาวาง</span> หรือ{' '}
                    <span className="text-indigo-600 hover:text-indigo-700 underline decoration-indigo-200 underline-offset-4">
                      คลิกเพื่อเลือกไฟล์
                    </span>
                    {allowMultiple && <span className="block text-xs text-slate-500 mt-1">(เลือกได้หลายไฟล์)</span>}
                  </>
                )}
              </p>
              <p className="text-sm text-slate-400">รองรับไฟล์ PDF (ขนาดไม่เกิน 20MB)</p>
          </div>
        </div>

        {hasFiles && (
            <div className="mt-4 card-white rounded-xl overflow-hidden border border-slate-200">
              <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100">
                <button
                  type="button"
                  onClick={(e) => { e.stopPropagation(); onClearFile() }}
                  className="text-xs text-red-500 hover:text-red-700 font-bold py-1 px-2 rounded hover:bg-red-50 flex items-center gap-1"
                >
                  <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                  </svg>
                  เปลี่ยนไฟล์
                </button>
                {showPasswordSection && (
                  <button
                    type="button"
                    onClick={(e) => { e.stopPropagation(); onShowPassword?.() }}
                    className="text-xs text-indigo-600 hover:text-indigo-800 font-bold flex items-center gap-1"
                  >
                    <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                    </svg>
                    ใส่รหัสผ่าน
                  </button>
                )}
              </div>
              {allowMultiple && files.length > 0 && (
                <div className="px-4 py-3 bg-slate-50/50">
                  <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">รายการไฟล์ที่อัปโหลด ({files.length})</p>
                  <ul className="max-h-32 overflow-y-auto space-y-1.5 pr-1 text-sm text-slate-700">
                    {files.map((f, i) => (
                      <li key={i} className="flex items-center gap-2 truncate">
                        <span className="flex-shrink-0 w-5 h-5 rounded bg-emerald-100 text-emerald-600 flex items-center justify-center text-xs font-bold">{i + 1}</span>
                        <span className="truncate" title={f.name}>{f.name}</span>
                        <span className="flex-shrink-0 text-xs text-slate-400">{formatSize(f.size)}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
        )}

        {(hasFiles || showPasswordSection) && (
            <div className="mt-6 space-y-4">
              {showPasswordSection && (
                <div className="card-white rounded-xl p-5 border border-amber-200 bg-amber-50">
                  <div className="space-y-3">
                    <p className="text-amber-800 font-medium text-sm">ไฟล์นี้มีรหัสผ่าน</p>
                    <p className="text-amber-600/80 text-xs">กรุณาใส่รหัสผ่านเพื่อเปิดไฟล์ PDF นี้</p>
                    <div className="flex gap-2">
                      <input
                        type="password"
                        placeholder="ใส่รหัสผ่าน..."
                        value={pdfPassword || ''}
                        className={`w-full bg-white border rounded-lg px-3 py-2 text-slate-800 text-sm focus:outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100 ${passwordError ? 'border-red-500' : 'border-amber-200'}`}
                        onChange={(e) => onPasswordChange?.(e.target.value)}
                      />
                    </div>
                    {passwordError && (
                      <p className="text-red-500 text-sm flex items-center gap-2">{passwordError}</p>
                    )}
                  </div>
                </div>
              )}
              <div className="card-white rounded-xl p-4 flex items-center justify-between">
                <div>
                  <p className="text-slate-800 text-sm font-bold">จำกัดหน้าสแกน (Optional)</p>
                  <p className="text-[10px] text-slate-400">ระบุจำนวนหน้าหรือปล่อยว่าง</p>
                </div>
                <div className="flex gap-2">
                  {scanMode === 'omoda' ? (
                    <input
                      type="text"
                      placeholder="1-5 หรือ all"
                      value={pagesRaw}
                      onChange={(e) => onPagesChange?.(e.target.value)}
                      className="flex-1 bg-slate-50 border border-slate-200 rounded-lg px-3 py-1.5 text-slate-800 text-sm focus:outline-none focus:border-indigo-500"
                    />
                  ) : (
                    <input
                      type="number"
                      min="0"
                      placeholder="-"
                      value={maxPages || ''}
                      onChange={(e) => onMaxPagesChange?.(parseInt(e.target.value) || 0)}
                      className="w-16 bg-slate-50 border border-slate-200 rounded-lg px-2 py-1.5 text-slate-800 text-center text-sm focus:outline-none focus:border-indigo-500 font-bold"
                    />
                  )}
                </div>
              </div>
            </div>
          )}

          {hasFiles && (
            <button
              type="button"
              onClick={onScan}
              className="btn-scan w-full mt-8 py-4 rounded-xl text-white font-bold text-lg shadow-xl shadow-indigo-500/20 inline-flex items-center justify-center gap-3 hover:scale-[1.02] active:scale-[0.98] transition-all duration-300"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
              เริ่มสแกนเอกสาร
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

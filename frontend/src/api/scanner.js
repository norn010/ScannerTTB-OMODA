const API_BASE = ''

export async function checkPdf(file) {
  const formData = new FormData()
  formData.append('file', file)
  try {
    const res = await fetch(`${API_BASE}/api/check-pdf`, { method: 'POST', body: formData })
    return await res.json()
  } catch {
    return { needs_password: false }
  }
}

export async function scanApi(files, { scanMode, maxPages = 0, pdfPassword = '', pagesRaw = '' }) {
  const formData = new FormData()
  const fileList = Array.isArray(files) ? files : [files]
  if (scanMode === 'omoda') {
    fileList.forEach((f) => formData.append('files', f))
    formData.append('pages_raw', pagesRaw)
  } else {
    formData.append('file', fileList[0])
    formData.append('max_pages', maxPages)
  }
  formData.append('pdf_password', pdfPassword)
  const url = scanMode === 'omoda' ? `${API_BASE}/api/scan-omoda` : `${API_BASE}/api/scan`
  let res
  try {
    res = await fetch(url, { method: 'POST', body: formData })
  } catch (err) {
    throw new Error('ไม่สามารถเชื่อมต่อกับเซิร์ฟเวอร์ได้ กรุณารัน Backend (python app.py) ก่อน')
  }
  let data
  try {
    data = await res.json()
  } catch {
    throw new Error('ไม่สามารถเชื่อมต่อกับเซิร์ฟเวอร์ได้ กรุณารัน Backend (python app.py) ก่อน')
  }
  if (!res.ok) {
    throw new Error(data.detail || 'เกิดข้อผิดพลาด')
  }
  return data
}

export async function importOmodaDbApi(data) {
  const tax_rows = data?.analysis?.tax_invoice_rows || []
  const res = await fetch(`${API_BASE}/api/import-omoda-db`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tax_invoice_rows: tax_rows }),
  })
  const json = await res.json()
  if (!res.ok) {
    throw new Error(json.detail || 'เกิดข้อผิดพลาด')
  }
  return json
}

export async function importDbApi(data) {
  const res = await fetch(`${API_BASE}/api/import-db`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ analysis: data.analysis }),
  })
  const json = await res.json()
  if (!res.ok) {
    throw new Error(json.detail || 'เกิดข้อผิดพลาด')
  }
  return json
}

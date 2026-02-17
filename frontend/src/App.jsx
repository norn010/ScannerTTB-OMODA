import { useState, useCallback } from 'react'
import { Routes, Route, useLocation } from 'react-router-dom'
import Header from './components/Header'
import UploadSection from './components/UploadSection'
import LoadingSection from './components/LoadingSection'
import ResultsSection from './components/ResultsSection'
import { checkPdf, scanApi } from './api/scanner'

function ScannerPage() {
  const location = useLocation()
  const scanMode = location.pathname === '/omoda' ? 'omoda' : 'ttb'

  const [view, setView] = useState('upload') // upload | loading | results | error
  const [selectedFiles, setSelectedFiles] = useState([])
  const [pdfPassword, setPdfPassword] = useState('')
  const [maxPages, setMaxPages] = useState(0)
  const [pagesRaw, setPagesRaw] = useState('')
  const [showPasswordSection, setShowPasswordSection] = useState(false)
  const [passwordError, setPasswordError] = useState('')
  const [loadingStep, setLoadingStep] = useState(1)
  const [loadingPercent, setLoadingPercent] = useState(0)
  const [loadingStatus, setLoadingStatus] = useState('กำลังเริ่มทำงาน...')
  const [resultData, setResultData] = useState(null)
  const [errorMessage, setErrorMessage] = useState('')

  const handleFileSelect = useCallback(async (files) => {
    const list = Array.isArray(files) ? files : (files ? [files] : [])
    if (!list.length) return
    setSelectedFiles(list)
    setPasswordError('')
    setShowPasswordSection(false)
    try {
      const res = await checkPdf(list[0])
      if (res.needs_password) setShowPasswordSection(true)
    } catch {
      // ignore
    }
  }, [])

  const handleClearFile = useCallback(() => {
    setSelectedFiles([])
    setPdfPassword('')
    setShowPasswordSection(false)
    setPasswordError('')
  }, [])

  const handleScan = useCallback(async () => {
    if (!selectedFiles.length) return

    setView('loading')
    setLoadingStep(1)
    setLoadingPercent(0)
    setLoadingStatus('กำลังเริ่มทำงาน...')

    let progress = 0
    const interval = setInterval(() => {
      if (progress < 90) progress += Math.random() * 2
      setLoadingPercent(Math.floor(progress))
      if (progress < 15) {
        setLoadingStep(1)
        setLoadingStatus('กำลังอัปโหลดไฟล์...')
      } else if (progress < 40) {
        setLoadingStep(2)
        setLoadingStatus('กำลังอ่านข้อมูล PDF...')
      } else if (progress < 85) {
        setLoadingStep(3)
        setLoadingStatus('Typhoon AI กำลังวิเคราะห์...')
      } else {
        setLoadingStep(4)
        setLoadingStatus('ตรวจสอบความถูกต้อง...')
      }
    }, 100)

    try {
      const data = await scanApi(selectedFiles, {
        scanMode,
        maxPages,
        pdfPassword,
        pagesRaw,
      })
      clearInterval(interval)
      setLoadingStep(4)
      setLoadingPercent(100)
      setResultData(data)
      setView('results')
      setErrorMessage('')
    } catch (err) {
      clearInterval(interval)
      if (err.message?.includes('รหัสผ่าน')) {
        setView('upload')
        setPasswordError('รหัสผ่านไม่ถูกต้อง กรุณาลองใหม่')
      } else {
        setErrorMessage(err.message || 'เกิดข้อผิดพลาด')
        setView('error')
      }
    }
  }, [selectedFiles, scanMode, maxPages, pdfPassword, pagesRaw])

  const handleReset = useCallback(() => {
    setView('upload')
    setSelectedFiles([])
    setPdfPassword('')
    setResultData(null)
    setErrorMessage('')
    setPasswordError('')
  }, [])

  return (
    <>
      <Header />
      <main className="max-w-7xl mx-auto px-6 pt-24 pb-12">
        {view === 'upload' && (
          <UploadSection
            scanMode={scanMode}
            selectedFiles={selectedFiles}
            onFileSelect={handleFileSelect}
            onClearFile={handleClearFile}
            onPasswordChange={setPdfPassword}
            onMaxPagesChange={setMaxPages}
            onPagesChange={setPagesRaw}
            showPasswordSection={showPasswordSection}
            passwordError={passwordError}
            pdfPassword={pdfPassword}
            maxPages={maxPages}
            pagesRaw={pagesRaw}
            onScan={handleScan}
          />
        )}

        {view === 'loading' && (
          <LoadingSection
            step={loadingStep}
            percent={loadingPercent}
            status={loadingStatus}
          />
        )}

        {view === 'results' && resultData && (
          <ResultsSection
            data={resultData}
            scanMode={scanMode}
            onReset={handleReset}
          />
        )}

        {view === 'error' && (
          <div className="min-h-[50vh] flex flex-col items-center justify-center">
            <div className="card-white p-8 rounded-2xl border border-red-200 max-w-lg text-center">
              <div className="text-red-500 text-6xl mb-4">!</div>
              <h2 className="text-xl font-bold text-slate-800 mb-2">เกิดข้อผิดพลาด</h2>
              <p className="text-slate-600 mb-6">{errorMessage}</p>
              <button
                onClick={handleReset}
                className="px-6 py-2 bg-indigo-600 text-white rounded-xl font-medium hover:bg-indigo-700"
              >
                ลองใหม่
              </button>
            </div>
          </div>
        )}
      </main>

      <footer className="border-t border-slate-200 mt-16 py-6 text-center text-slate-500 text-sm">
        <p>ScannerTTB v1.0 - Built with FastAPI + React + Typhoon AI</p>
      </footer>
    </>
  )
}

export default function App() {
  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <Routes>
        <Route path="/" element={<ScannerPage />} />
        <Route path="/omoda" element={<ScannerPage />} />
      </Routes>
    </div>
  )
}

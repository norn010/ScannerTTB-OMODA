# ScannerTTB React Frontend

Frontend แบบ React + Vite สำหรับ ScannerTTB

## การติดตั้ง

```bash
cd frontend
npm install
```

## การรัน (Development)

```bash
npm run dev
```

เปิด http://localhost:5173

**หมายเหตุ:** ต้องรัน FastAPI backend ด้วย (`python app.py` ที่โฟลเดอร์หลัก) เพื่อให้ API ทำงาน (มี proxy ไปที่ port 8000)

## Build สำหรับ Production

```bash
npm run build
```

จากนั้นตั้งค่า `USE_REACT=true` ใน `.env` และรัน FastAPI - ระบบจะ serve ไฟล์จาก `frontend/dist`

## โครงสร้าง Components

- `Header.jsx` - Header พร้อมปุ่ม ScannerTTB / OMODA
- `UploadSection.jsx` - ส่วนอัปโหลดไฟล์และตัวเลือก
- `LoadingSection.jsx` - หน้าจอโหลดระหว่างสแกน
- `ResultsSection.jsx` - แสดงผลลัพธ์ (รวม TTBResults และ OMODAResults)
- `results/TTBResults.jsx` - ผลลัพธ์ Bill For Collection
- `results/OMODAResults.jsx` - ผลลัพธ์ OMODA Tax Invoice

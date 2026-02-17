import asyncio
import os
import re
import json
import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, Form, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
import pdfplumber
import httpx

# Database imports
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text, Unicode, UnicodeText
from sqlalchemy.orm import sessionmaker, Session, relationship, declarative_base

load_dotenv()

app = FastAPI(title="ScannerTTB - Bill For Collection Scanner")

# CORS for React dev server (port 5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup templates
BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Static files
static_dir = BASE_DIR / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# React build static files (when USE_REACT=true)
if (REACT_DIST := BASE_DIR / "frontend" / "dist").exists():
    app.mount("/assets", StaticFiles(directory=str(REACT_DIST / "assets")), name="react_assets")

# Upload directory
upload_dir = BASE_DIR / "uploads"
upload_dir.mkdir(exist_ok=True)

TYPHOON_API_KEY = os.getenv("TYPHOON_API_KEY", "")
TYPHOON_API_URL = "https://api.opentyphoon.ai/v1/chat/completions"
TYPHOON_MODEL = "typhoon-v2.5-30b-a3b-instruct"

# ======== DATABASE SETUP ========
# Connection string for SQL Server (Trusted Connection)
DATABASE_URL = os.getenv("DATABASE_URL", "mssql+pyodbc://@GAME\SQLEXPRESS/ScannerDB?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes&TrustServerCertificate=yes")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Bill(Base):
    __tablename__ = "Bills"
    Id = Column(Integer, primary_key=True, index=True)
    BillNumber = Column("เลขที่บิล", Unicode(100))
    CustomerName = Column("ชื่อลูกค้า", Unicode(255))
    BillDate = Column("วันที่", Unicode(50))
    Address = Column("ที่อยู่", UnicodeText)
    CreditLineNo = Column("เลขวงเงิน", Unicode(100))
    Ref1 = Column("อ้างอิง1", Unicode(100))
    Ref2 = Column("อ้างอิง2", Unicode(100))
    TotalAmount = Column("ยอดเงินรวม", Float)
    CalculatedTotal = Column("ยอดเงินคำนวณ", Float)
    BankName = Column("ชื่อธนาคาร", Unicode(255))
    TotalPages = Column("จำนวนหน้าทั้งหมด", Integer)
    CreatedAt = Column("วันที่สร้าง", DateTime, default=datetime.datetime.utcnow)
    
    items = relationship("BillItem", back_populates="bill")
    verification = relationship("Verification", back_populates="bill", uselist=False)

class BillItem(Base):
    __tablename__ = "BillItems"
    Id = Column(Integer, primary_key=True, index=True)
    BillId = Column("ลำดับ", Integer, ForeignKey("Bills.Id"))
    ChassisNumber = Column("เลขตัวถัง", Unicode(100))
    Status = Column("สถานะ", Unicode(50))
    Description = Column("รายการ", Unicode(255))
    Period = Column("ระยะเวลา", Unicode(50))
    Days = Column("จำนวนวัน", Unicode(50))
    InterestRate = Column("อัตราดอกเบี้ย", Unicode(50))
    DueDate = Column("วันครบกำหนด", Unicode(50))
    Principal = Column("เงินต้น", Unicode(100))
    AmountDue = Column("ยอดที่ต้องชำระ", Float)
    PageNumber = Column("หน้าที่", Integer)
    
    bill = relationship("Bill", back_populates="items")

class Verification(Base):
    __tablename__ = "Verifications"
    Id = Column(Integer, primary_key=True, index=True)
    BillId = Column("ไอดีบิล", Integer, ForeignKey("Bills.Id"))
    DataCompleteness = Column("ความสมบูรณ์ของข้อมูล", Unicode(50))
    AmountCheck = Column("ตรวจสอบยอดเงิน", Unicode(255))
    Notes = Column("หมายเหตุ", UnicodeText)
    Recommendation = Column("ข้อเสนอแนะ", UnicodeText)
    
    bill = relationship("Bill", back_populates="verification")

# Create tables if they don't exist
Base.metadata.create_all(bind=engine)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def extract_from_pdf(pdf_path: str, max_pages: int = 0, password: str = "") -> dict:
    """Extract structured data from Bill For Collection PDF using pdfplumber table extraction.

    Args:
        pdf_path: Path to the PDF file
        max_pages: Maximum number of pages to process (0 = all pages)
        password: Password for encrypted PDF (empty string if not encrypted)

    Returns:
        dict with bill_info, items, summary, and raw_text
    """
    bill_info = {
        "bill_number": "",
        "customer_name": "",
        "date": "",
        "address": "",
        "credit_line_no": "",
        "ref1": "",
        "ref2": "",
    }
    items = []
    raw_text_pages = []
    total_amount = ""
    total_amount_text = ""
    bank_name = ""
    total_pdf_pages = 0

    open_kwargs = {}
    if password:
        open_kwargs["password"] = password

    with pdfplumber.open(pdf_path, **open_kwargs) as pdf:
        total_pdf_pages = len(pdf.pages)
        pages_to_process = total_pdf_pages if max_pages <= 0 else min(max_pages, total_pdf_pages)

        for page_idx in range(pages_to_process):
            page = pdf.pages[page_idx]
            page_text = page.extract_text() or ""
            raw_text_pages.append(page_text)

            # --- Extract header info from first page ---
            if page_idx == 0:
                bill_info = _parse_header(page_text)

            # --- Extract table data ---
            table = page.extract_table()
            if table:
                for row_idx, row in enumerate(table):
                    # Skip header row (first row of each page table)
                    if row_idx == 0:
                        continue

                    # Ensure row has enough columns
                    if len(row) < 8:
                        continue

                    chassis_raw = (row[0] or "").strip()
                    period = (row[2] or "").strip()
                    days = (row[3] or "").strip()
                    interest_rate = (row[4] or "").strip()
                    due_date = (row[5] or "").strip()
                    principal = (row[6] or "").strip()
                    amount_due = (row[7] or "").strip()

                    # Skip if no chassis number
                    if not chassis_raw:
                        continue

                    # Parse chassis number and status
                    chassis_number, status = _parse_chassis_status(chassis_raw)

                    # Skip if chassis doesn't look valid
                    if not re.match(r"^[A-Z0-9]{10,}", chassis_number):
                        continue

                    items.append({
                        "chassis_number": chassis_number,
                        "status": status,
                        "description": "ดอกเบี้ย",
                        "period": period,
                        "days": days,
                        "interest_rate": interest_rate,
                        "due_date": due_date,
                        "principal": principal,
                        "amount_due": amount_due,
                        "page_number": page_idx + 1,
                    })

            # --- Extract total from last page ---
            if page_idx == pages_to_process - 1:
                total_amount, total_amount_text, bank_name = _parse_footer(page_text)

    # Calculate totals
    closed_count = sum(1 for item in items if item["status"] == "Closed")
    active_count = sum(1 for item in items if item["status"] == "Active")
    
    # Calculate sum from items
    calculated_total = 0.0
    for item in items:
        try:
            calculated_total += float(item["amount_due"].replace(",", ""))
        except (ValueError, AttributeError):
            pass

    raw_text = "\n\n--- หน้า ---\n\n".join(raw_text_pages)

    return {
        "bill_info": bill_info,
        "items": items,
        "summary": {
            "total_items": len(items),
            "total_amount": total_amount or f"{calculated_total:,.2f}",
            "total_amount_text": total_amount_text,
            "closed_items": closed_count,
            "active_items": active_count,
            "bank_name": bank_name,
            "calculated_total": f"{calculated_total:,.2f}",
            "total_pdf_pages": total_pdf_pages,
            "pages_processed": pages_to_process,
        },
        "raw_text": raw_text,
    }


def _parse_chassis_status(raw: str) -> tuple:
    """Parse chassis number and Closed/Active status from raw cell value."""
    raw = raw.replace("\n", " ").strip()
    if "(Closed" in raw:
        chassis = raw.split("(Closed")[0].strip()
        return chassis, "Closed"
    return raw.strip(), "Active"


def _parse_header(text: str) -> dict:
    """Parse header information from page text."""
    info = {
        "bill_number": "",
        "customer_name": "",
        "date": "",
        "address": "",
        "credit_line_no": "",
        "ref1": "",
        "ref2": "",
    }

    # Bill number
    m = re.search(r"Bill For Collection\s+.*?:\s*(\d+)", text)
    if m:
        info["bill_number"] = m.group(1)

    # Date
    m = re.search(r"(\d{1,2}/\d{1,2}/\d{4})\s*$", text, re.MULTILINE)
    if m:
        info["date"] = m.group(1)

    # Credit Line No
    m = re.search(r"Credit Line No\.\s*:\s*(\S+)", text)
    if m:
        info["credit_line_no"] = m.group(1)

    # Ref 1
    m = re.search(r"Ref 1\s*:\s*(\S+)", text)
    if m:
        info["ref1"] = m.group(1)

    # Ref 2
    m = re.search(r"Ref 2\s*:\s*(\S+)", text)
    if m:
        info["ref2"] = m.group(1)

    # For Thai text fields, use the text as-is from the PDF reader
    # (extract_text may have encoding issues in console but data is correct)
    lines = text.split("\n")
    for line in lines:
        # Customer name line contains the date at the end
        if ":" in line and re.search(r"\d{1,2}/\d{1,2}/\d{4}", line):
            # This might be the customer name line
            parts = line.split(":")
            if len(parts) >= 2 and "Bill" not in line and "Credit" not in line:
                name_part = parts[1].strip()
                # Remove date part
                name_part = re.sub(r"\s+.*\d{1,2}/\d{1,2}/\d{4}", "", name_part).strip()
                if name_part:
                    info["customer_name"] = name_part

        # Address line
        if ":" in line and "Credit Line" in line:
            addr_part = line.split(":")[1].strip()
            addr_part = re.sub(r"\s*Credit Line.*", "", addr_part).strip()
            if addr_part:
                info["address"] = addr_part

    return info


def _parse_footer(text: str) -> tuple:
    """Parse footer from last processed page to get total amount."""
    total_amount = ""
    total_amount_text = ""
    bank_name = ""

    # Total amount pattern: number at end after parenthesized text
    m = re.search(r"\((.+?)\)\s+([\d,]+\.\d{2})\s*$", text, re.MULTILINE)
    if m:
        total_amount_text = m.group(1)
        total_amount = m.group(2)

    # Bank name
    m = re.search(r"(ธนาคาร.+?)(?:\n|$)", text)
    if not m:
        # Try to find TTB reference
        if "TTB" in text or "ทหารไทย" in text or "ธนชาต" in text:
            bank_name = "ธนาคารทหารไทยธนชาต จำกัด (มหาชน)"
    else:
        bank_name = m.group(1).strip()

    return total_amount, total_amount_text, bank_name


async def verify_with_typhoon(parsed_data: dict) -> dict:
    """Send a compact summary to Typhoon AI for verification."""

    summary_text = f"""ข้อมูลที่แยกได้จากเอกสาร Bill For Collection ของธนาคาร TTB:

ข้อมูล Bill:
- เลขที่: {parsed_data['bill_info']['bill_number']}
- วันที่: {parsed_data['bill_info']['date']}
- Credit Line No: {parsed_data['bill_info']['credit_line_no']}
- Ref 1: {parsed_data['bill_info']['ref1']}
- Ref 2: {parsed_data['bill_info']['ref2']}

สรุป:
- จำนวนรายการ: {parsed_data['summary']['total_items']}
- Closed: {parsed_data['summary']['closed_items']} / Active: {parsed_data['summary']['active_items']}
- ยอดรวมจากเอกสาร: {parsed_data['summary']['total_amount']} บาท
- ยอดรวมคำนวณจากรายการ: {parsed_data['summary']['calculated_total']} บาท
- จำนวนหน้าทั้งหมด: {parsed_data['summary']['total_pdf_pages']}
- จำนวนหน้าที่ประมวลผล: {parsed_data['summary']['pages_processed']}

ตัวอย่าง 5 รายการแรก:
"""
    for i, item in enumerate(parsed_data["items"][:5]):
        summary_text += f"  {i+1}. [{item['status']}] {item['chassis_number']} | {item['period']} | {item['days']}วัน | {item['interest_rate']}% | เงินต้น {item['principal']} | ดอกเบี้ย {item['amount_due']}\n"

    if len(parsed_data["items"]) > 5:
        summary_text += f"  ... (อีก {len(parsed_data['items']) - 5} รายการ)\n"

    system_prompt = """คุณเป็นผู้ตรวจสอบเอกสารทางการเงิน กรุณาตรวจสอบข้อมูลสรุปจากเอกสาร Bill For Collection และตอบเป็น JSON:
{
  "verification": {
    "data_completeness": "เปอร์เซ็นต์ความสมบูรณ์",
    "amount_check": "ผลตรวจสอบยอดรวม",
    "issues_found": ["ปัญหาที่พบ"],
    "notes": "หมายเหตุ",
    "recommendation": "คำแนะนำ"
  }
}
ตอบเฉพาะ JSON เท่านั้น"""

    headers = {
        "Authorization": f"Bearer {TYPHOON_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": TYPHOON_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": summary_text},
        ],
        "max_tokens": 2048,
        "temperature": 0.1,
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            response = await client.post(TYPHOON_API_URL, headers=headers, json=payload)

            if response.status_code != 200:
                return _default_verification(f"Typhoon API error: {response.status_code}")

            result = response.json()
            content = result["choices"][0]["message"]["content"]

            # Parse JSON from response
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            return json.loads(content.strip())
        except Exception as e:
            return _default_verification(str(e))


def _default_verification(error_msg: str = "") -> dict:
    return {
        "verification": {
            "data_completeness": "N/A",
            "amount_check": "ไม่สามารถตรวจสอบได้",
            "issues_found": [error_msg] if error_msg else [],
            "notes": "ข้อมูลที่แสดงมาจากการแยกข้อมูลตารางโดยตรงจาก PDF",
            "recommendation": "กรุณาตรวจสอบข้อมูลด้วยตนเอง",
        }
    }


# ======== ROUTES ========

# React SPA - serve built frontend if exists
REACT_DIST = BASE_DIR / "frontend" / "dist"
USE_REACT = os.getenv("USE_REACT", "false").lower() == "true"


def _serve_react_spa(path: str = "index.html"):
    """Serve React SPA index.html for client-side routing."""
    index_path = REACT_DIST / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return None


@app.get("/")
async def index(request: Request):
    if USE_REACT and REACT_DIST.exists():
        return FileResponse(str(REACT_DIST / "index.html"))
    return templates.TemplateResponse("index.html", {"request": request, "scan_mode": "ttb"})


@app.get("/omoda")
async def omoda_page(request: Request):
    if USE_REACT and REACT_DIST.exists():
        return FileResponse(str(REACT_DIST / "index.html"))
    return templates.TemplateResponse("index.html", {"request": request, "scan_mode": "omoda"})


@app.post("/api/check-pdf")
async def check_pdf(file: UploadFile = File(...)):
    """Check if a PDF file is encrypted/password-protected."""
    if not file.filename.lower().endswith(".pdf"):
        return JSONResponse(content={"needs_password": False, "error": "ไม่ใช่ไฟล์ PDF"})

    temp_path = upload_dir / f"check_{file.filename}"
    try:
        contents = await file.read()
        with open(temp_path, "wb") as f:
            f.write(contents)

        try:
            # Try to open without password
            with pdfplumber.open(str(temp_path)) as pdf:
                # Accessing pages usually triggers decryption attempt
                if len(pdf.pages) == 0:
                     return JSONResponse(content={"needs_password": True})
                
                # Try to extract text from first page - some encrypted files open but fail on read
                try:
                    pdf.pages[0].extract_text()
                except Exception:
                     # Failed to read content
                     return JSONResponse(content={"needs_password": True})
            
            return JSONResponse(content={"needs_password": False})
            
        except Exception as e:
            error_msg = str(e).lower()
            print(f"PDF Check Error for {file.filename}: {error_msg}")
            
            # Assume any error during open means it might be encrypted or corrupted
            # It's safer to ask for password than to fail silently
            return JSONResponse(content={"needs_password": True})

    except Exception as e:
         return JSONResponse(content={"needs_password": False, "error": f"Upload error: {str(e)}"})
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except:
                pass


@app.post("/api/scan")
async def scan_document(
    file: UploadFile = File(...),
    max_pages: int = Form(default=0),
    pdf_password: str = Form(default=""),
):
    """Upload and scan a PDF document.
    max_pages=0 means process all pages.
    pdf_password: password for encrypted PDF files.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="กรุณาอัปโหลดไฟล์ PDF เท่านั้น")

    temp_path = upload_dir / file.filename
    try:
        contents = await file.read()
        with open(temp_path, "wb") as f:
            f.write(contents)

        # Step 1: Extract structured data from PDF tables
        try:
            parsed = extract_from_pdf(str(temp_path), max_pages=max_pages, password=pdf_password)
        except Exception as e:
            error_msg = str(e).lower()
            if "password" in error_msg or "encrypt" in error_msg or "decrypt" in error_msg:
                raise HTTPException(
                    status_code=401,
                    detail="ไฟล์ PDF มีรหัสผ่าน กรุณาใส่รหัสผ่านที่ถูกต้อง",
                )
            raise

        if not parsed["items"]:
            raise HTTPException(
                status_code=400,
                detail="ไม่พบข้อมูลตารางในไฟล์ PDF",
            )

        # Step 2: Verify with Typhoon AI
        verification = _default_verification()
        if TYPHOON_API_KEY and TYPHOON_API_KEY != "your_typhoon_api_key_here":
            verification = await verify_with_typhoon(parsed)

        # Build response
        analysis = {
            "bill_info": parsed["bill_info"],
            "items": parsed["items"],
            "summary": parsed["summary"],
            "verification": verification.get("verification", {}),
        }

        return JSONResponse(content={
            "success": True,
            "filename": file.filename,
            "extracted_text_preview": parsed["raw_text"][:2000],
            "total_pages": parsed["summary"]["total_pdf_pages"],
            "pages_processed": parsed["summary"]["pages_processed"],
            "analysis": analysis,
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"เกิดข้อผิดพลาด: {str(e)}")
    finally:
        if temp_path.exists():
            temp_path.unlink()


@app.post("/api/scan-omoda")
async def scan_omoda(
    files: list[UploadFile] = File(..., description="ไฟล์ PDF หนึ่งหรือหลายไฟล์"),
    pdf_password: str = Form(default=""),
    pages_raw: str = Form(default=""),
):
    """Scan OMODA Tax Invoice PDF(s) using Typhoon OCR. รองรับหลายไฟล์"""
    if not files:
        raise HTTPException(status_code=400, detail="กรุณาอัปโหลดไฟล์ PDF ก่อน")

    for f in files:
        if not f.filename or not f.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail=f"ไฟล์ {f.filename or 'ไม่ระบุ'} ไม่ใช่ PDF")

    api_key = os.getenv("TYPHOON_API_KEY", "")
    if not api_key or api_key == "your_typhoon_api_key_here":
        raise HTTPException(status_code=400, detail="กรุณาตั้งค่า TYPHOON_API_KEY ใน .env")

    uploaded_list: list[tuple[bytes, str]] = []
    try:
        for f in files:
            contents = await f.read()
            uploaded_list.append((contents, f.filename or "unknown.pdf"))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"อ่านไฟล์ไม่สำเร็จ: {str(e)}")

    def _run():
        from omoda_scanner import run_omoda_scan_multi
        return run_omoda_scan_multi(
            uploaded_files=uploaded_list,
            pdf_password=pdf_password.strip(),
            api_key=api_key,
            pages_raw=pages_raw.strip(),
        )

    try:
        result = await asyncio.to_thread(_run)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"เกิดข้อผิดพลาด: {str(e)}")

    tax_rows = result.get("tax_invoice_rows", [])
    return JSONResponse(content={
        "success": True,
        "filename": ", ".join(f.filename for f in files) if len(files) > 1 else (files[0].filename if files else ""),
        "files_count": len(files),
        "scan_mode": "omoda",
        "total_pages": result.get("total_pages", 0),
        "elapsed_seconds": result.get("elapsed_seconds", 0),
        "extracted_text_preview": (result.get("extracted_text", "") or "")[:2000],
        "analysis": {
            "tax_invoice_rows": tax_rows,
            "summary": {
                "total_items": len(tax_rows),
                "total_pdf_pages": result.get("total_pages", 0),
                "files_processed": result.get("files_processed", len(files)),
            },
        },
    })


@app.post("/api/import-db")
async def import_to_db(request: Request, db: Session = Depends(get_db)):
    """Save scanned analysis data to SQL Server."""
    def clean_num(val):
        if not val: return 0.0
        try:
            return float(str(val).replace(",", "").strip())
        except:
            return 0.0

    try:
        data = await request.json()
        analysis = data.get("analysis")
        if not analysis:
            raise HTTPException(status_code=400, detail="ไม่พบข้อมูล analysis")

        bill_info = analysis.get("bill_info", {})
        summary = analysis.get("summary", {})
        verification_data = analysis.get("verification", {})

        # 1. Create Bill record
        db_bill = Bill(
            BillNumber=bill_info.get("bill_number"),
            CustomerName=bill_info.get("customer_name"),
            BillDate=bill_info.get("date"),
            Address=bill_info.get("address"),
            CreditLineNo=bill_info.get("credit_line_no"),
            Ref1=bill_info.get("ref1"),
            Ref2=bill_info.get("ref2"),
            TotalAmount=clean_num(summary.get("total_amount")),
            CalculatedTotal=clean_num(summary.get("calculated_total")),
            BankName=summary.get("bank_name"),
            TotalPages=summary.get("total_pdf_pages")
        )
        db.add(db_bill)
        db.flush()  # To get db_bill.Id

        # 2. Create BillItems
        for item in analysis.get("items", []):
            db_item = BillItem(
                BillId=db_bill.Id,
                ChassisNumber=item.get("chassis_number"),
                Status=item.get("status"),
                Description=item.get("description", "ดอกเบี้ย"),
                Period=item.get("period"),
                Days=item.get("days"),
                InterestRate=item.get("interest_rate"),
                DueDate=item.get("due_date"),
                Principal=str(item.get("principal", "")),
                AmountDue=clean_num(item.get("amount_due")),
                PageNumber=item.get("page_number")
            )
            db.add(db_item)

        # 3. Create Verification record
        if verification_data:
            issues = verification_data.get("issues_found", [])
            issues_str = ", ".join(issues) if isinstance(issues, list) else str(issues)
            
            db_verify = Verification(
                BillId=db_bill.Id,
                DataCompleteness=verification_data.get("data_completeness"),
                AmountCheck=verification_data.get("amount_check"),
                Notes=f"{issues_str}\n\n{verification_data.get('notes', '')}".strip(),
                Recommendation=verification_data.get("recommendation")
            )
            db.add(db_verify)

        db.commit()
        return {"success": True, "bill_id": db_bill.Id}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database Import Error: {str(e)}")


OMODA_COLUMNS = [
    "บริษัท",
    "เลขที่ประจำตัวผู้เสียภาษี TaxID",
    "เลขที่ใบกำกับภาษี Tax Invoice",
    "วันที่ Date",
    "ยอดเงินสุทธิ / Net Amount",
    "ภาษีมูลค่าเพิ่ม / Vat",
]


def _get_omoda_db_connection():
    """สร้าง connection ไป ExcelOmodaDB (สร้าง DB ถ้ายังไม่มี)"""
    from urllib.parse import urlparse, parse_qs, unquote_plus

    env_url = os.getenv("DATABASE_URL", "").strip()
    if not env_url or "mssql" not in env_url:
        base = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=.;Trusted_Connection=yes;TrustServerCertificate=yes;"
        master = base
        target = base + "DATABASE=master;"
        omoda = base + "DATABASE=ExcelOmodaDB;"
    else:
        parsed = urlparse(env_url)
        server = parsed.netloc.lstrip("@") or "."
        qs = parse_qs(parsed.query)
        driver = unquote_plus(qs.get("driver", ["ODBC Driver 17 for SQL Server"])[0])
        tc = qs.get("trusted_connection", ["yes"])[0]
        tsc = qs.get("TrustServerCertificate", ["yes"])[0]
        base = f"DRIVER={{{driver}}};SERVER={server};Trusted_Connection={tc};TrustServerCertificate={tsc};"
        target = base + "DATABASE=master;"
        omoda = base + "DATABASE=ExcelOmodaDB;"
    return target, omoda


@app.post("/api/import-omoda-db")
async def import_omoda_to_db(request: Request):
    """Import OMODA Tax Invoice ไป ExcelOmodaDB (สร้าง DB/ตารางถ้ายังไม่มี)"""
    try:
        import pyodbc
    except ModuleNotFoundError:
        raise HTTPException(status_code=500, detail="ยังไม่ได้ติดตั้ง pyodbc กรุณารัน: pip install pyodbc")

    try:
        data = await request.json()
        tax_rows = data.get("tax_invoice_rows") or data.get("analysis", {}).get("tax_invoice_rows") or []
        if not tax_rows:
            raise HTTPException(status_code=400, detail="ไม่พบข้อมูล Tax Invoice สำหรับนำเข้า")

        master_conn_str, omoda_conn_str = _get_omoda_db_connection()

        conn_master = pyodbc.connect(master_conn_str, autocommit=True)
        cur_master = conn_master.cursor()
        cur_master.execute("IF DB_ID('ExcelOmodaDB') IS NULL CREATE DATABASE [ExcelOmodaDB];")
        conn_master.close()

        conn = pyodbc.connect(omoda_conn_str)
        cur = conn.cursor()

        table_name = "OmodaTaxInvoices"
        col_defs = ", ".join([
            f"[{c.replace(']', ']]')}] NVARCHAR(MAX) NULL" for c in OMODA_COLUMNS
        ])
        cur.execute(f"""
            IF OBJECT_ID('dbo.{table_name}', 'U') IS NULL
            CREATE TABLE dbo.{table_name} ({col_defs});
        """)
        conn.commit()

        col_list = ", ".join([f"[{c.replace(']', ']]')}]" for c in OMODA_COLUMNS])
        placeholders = ", ".join(["?"] * len(OMODA_COLUMNS))
        insert_sql = f"INSERT INTO dbo.{table_name} ({col_list}) VALUES ({placeholders})"

        inserted = 0
        for row in tax_rows:
            values = [str(row.get(c, "") or "").strip() for c in OMODA_COLUMNS]
            cur.execute(insert_sql, values)
            inserted += 1

        conn.commit()
        conn.close()
        return JSONResponse(content={
            "success": True,
            "db_name": "ExcelOmodaDB",
            "table_name": f"dbo.{table_name}",
            "rows_inserted": inserted,
        })
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"นำเข้าฐานข้อมูล OMODA ไม่สำเร็จ: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

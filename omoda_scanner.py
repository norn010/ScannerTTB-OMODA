"""
OMODA Tax Invoice Scanner - Logic from OCR OMODA v2
"""
import io
import json
import os
import re
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Optional

import requests
from pypdf import PdfReader, PdfWriter

TYPHOON_OCR_URL = "https://api.opentyphoon.ai/v1/ocr"


def _normalize_for_lookup(value: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", (value or "").lower())


def _find_token_after_label(
    lines: list[str],
    label_keywords: list[str],
    token_pattern: str,
    lookahead_lines: int = 2,
) -> str:
    normalized_keywords = [_normalize_for_lookup(k) for k in label_keywords]
    token_re = re.compile(token_pattern, flags=re.IGNORECASE)
    for index, line in enumerate(lines):
        normalized_line = _normalize_for_lookup(line)
        if not any(kw in normalized_line for kw in normalized_keywords):
            continue
        inline_match = token_re.search(line)
        if inline_match:
            return inline_match.group(1) if inline_match.lastindex else inline_match.group(0)
        for candidate in lines[index + 1 : index + 1 + max(lookahead_lines, 0)]:
            m = token_re.search(candidate)
            if m:
                return m.group(1) if m.lastindex else m.group(0)
    return ""


def _find_value_after_label(lines: list[str], label_keywords: list[str]) -> str:
    money_pattern = re.compile(r"[0-9][0-9,]*\.[0-9]{2}\)?")
    normalized_keywords = [_normalize_for_lookup(k) for k in label_keywords]
    for index, line in enumerate(lines):
        normalized_line = _normalize_for_lookup(line)
        if not any(kw in normalized_line for kw in normalized_keywords):
            continue
        for candidate in lines[index + 1 : index + 4]:
            m = money_pattern.search(candidate)
            if m:
                return m.group(0)
    return ""


def _extract_amounts_from_totals_block(lines: list[str]) -> dict[str, str]:
    money_pattern = re.compile(r"([0-9][0-9,]*\.[0-9]{2}\)?)")

    def detect_label(norm: str) -> str:
        if "totalamount" in norm:
            return "total_amount"
        if "discount" in norm:
            return "discount"
        if "beforevat" in norm:
            return "before_vat"
        if "withholdingtax" in norm:
            return "withholding_tax"
        if "netamount" in norm:
            return "net_amount"
        if "vat" in norm and "beforevat" not in norm:
            return "vat"
        if "nettotal" in norm:
            return "net_total"
        return ""

    label_rows: list[tuple[str, int]] = []
    amounts: dict[str, str] = {}
    seen: set[str] = set()
    for index, line in enumerate(lines):
        label = detect_label(_normalize_for_lookup(line))
        if not label or label in seen:
            continue
        seen.add(label)
        label_rows.append((label, index))
        m = money_pattern.search(line)
        if m:
            amounts[label] = m.group(1)
    if not label_rows:
        return amounts
    if amounts.get("net_amount") or amounts.get("vat"):
        return amounts
    last_idx = label_rows[-1][1]
    candidates = []
    for line in lines[last_idx + 1 : last_idx + 30]:
        m = money_pattern.search(line)
        if m:
            candidates.append(m.group(1))
            if len(candidates) >= len(label_rows):
                break
    if len(candidates) >= len(label_rows):
        for idx, (label, _) in enumerate(label_rows):
            if not amounts.get(label):
                amounts[label] = candidates[idx]
    return amounts


def extract_tax_invoice_row(extracted_text: str) -> Optional[dict[str, str]]:
    lines = [line.strip() for line in (extracted_text or "").splitlines() if line.strip()]
    if not lines:
        return None
    text_blob = "\n".join(lines)

    company = ""
    for line in lines:
        if "omoda" in line.lower() and "jaecoo" in line.lower():
            company = "บริษัท โอโมดา แอนด์ เจคู (ประเทศไทย) จำกัด (สำนักงานใหญ่)"
            break

    tax_id = _find_token_after_label(
        lines,
        ["TaxID", "Tax ID", "เลขประจำตัวผู้เสียภาษี", "เลขที่ประจำตัวผู้เสียภาษี"],
        r"([0-9]{10,13})",
    )
    if not tax_id:
        m = re.search(r"Tax\s*ID\s*:\s*([0-9]{10,13})", text_blob, re.IGNORECASE)
        tax_id = m.group(1) if m else ""
    if not company and tax_id == "0105567128630":
        company = "บริษัท โอโมดา แอนด์ เจคู (ประเทศไทย) จำกัด (สำนักงานใหญ่)"

    invoice_no = ""
    m = re.search(r"Tax\s*Invoice[^\n\r0-9]{0,30}([0-9]{7,12})", text_blob, re.IGNORECASE)
    if m:
        invoice_no = m.group(1)
    if not invoice_no:
        idxs = [i for i, line in enumerate(lines) if "taxinvoice" in _normalize_for_lookup(line)]
        for idx in idxs:
            w = " ".join(lines[idx : idx + 3])
            c = re.search(r"\b([0-9]{7,12})\b", w)
            if c:
                invoice_no = c.group(1)
                break

    date_value = _find_token_after_label(lines, ["Date", "วันที่"], r"(\d{2}/\d{2}/\d{4})")
    if not date_value:
        m = re.search(r"Date\s*:\s*(\d{2}/\d{2}/\d{4})", text_blob, re.IGNORECASE)
        date_value = m.group(1) if m else ""

    totals = _extract_amounts_from_totals_block(lines)
    net_amount = totals.get("net_amount", "") or _find_value_after_label(
        lines, ["Net Amount", "ยอดเงินสุทธิ"]
    )
    vat_amount = totals.get("vat", "") or _find_value_after_label(
        lines, ["Vat", "ภาษีมูลค่าเพิ่ม"]
    )

    row = {
        "บริษัท": company,
        "เลขที่ประจำตัวผู้เสียภาษี TaxID": tax_id,
        "เลขที่ใบกำกับภาษี Tax Invoice": invoice_no,
        "วันที่ Date": date_value,
        "ยอดเงินสุทธิ / Net Amount": net_amount,
        "ภาษีมูลค่าเพิ่ม / Vat": vat_amount,
    }
    if not any([row["เลขที่ประจำตัวผู้เสียภาษี TaxID"], row["เลขที่ใบกำกับภาษี Tax Invoice"], row["วันที่ Date"]]):
        return None
    return row


def extract_tax_invoice_rows_from_result(result: dict[str, Any]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    page_texts = result.get("page_texts", []) or []
    extracted_text = result.get("extracted_text", "") or ""
    if page_texts:
        for page_text in page_texts:
            r = extract_tax_invoice_row(page_text)
            if r:
                rows.append(r)
    else:
        r = extract_tax_invoice_row(extracted_text)
        if r:
            rows.append(r)
    seen: set[tuple] = set()
    unique = []
    for r in rows:
        key = (
            r.get("บริษัท", ""),
            r.get("เลขที่ประจำตัวผู้เสียภาษี TaxID", ""),
            r.get("เลขที่ใบกำกับภาษี Tax Invoice", ""),
            r.get("วันที่ Date", ""),
            r.get("ยอดเงินสุทธิ / Net Amount", ""),
            r.get("ภาษีมูลค่าเพิ่ม / Vat", ""),
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(r)
    return unique


def parse_pages_input(pages_raw: str) -> Optional[list[int]]:
    raw = (pages_raw or "").strip().lower()
    if not raw or raw == "all":
        return None
    normalized = raw.replace(" ", "")
    tokens = [t for t in normalized.split(",") if t]
    if not tokens:
        return None
    pages_set = set()
    for token in tokens:
        if "-" in token:
            parts = token.split("-")
            if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
                raise ValueError("รูปแบบ Pages ไม่ถูกต้อง")
            start, end = int(parts[0]), int(parts[1])
            if start <= 0 or end <= 0 or start > end:
                raise ValueError("รูปแบบ Pages ไม่ถูกต้อง")
            pages_set.update(range(start, end + 1))
        else:
            if not token.isdigit():
                raise ValueError("รูปแบบ Pages ไม่ถูกต้อง")
            p = int(token)
            if p <= 0:
                raise ValueError("รูปแบบ Pages ไม่ถูกต้อง")
            pages_set.add(p)
    return sorted(pages_set) if pages_set else None


def get_pdf_page_count(file_path: str) -> int:
    return len(PdfReader(file_path).pages)


def save_unlocked_pdf(uploaded_bytes: bytes, password: Optional[str]) -> str:
    reader = PdfReader(io.BytesIO(uploaded_bytes))
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as f:
        if not reader.is_encrypted:
            f.write(uploaded_bytes)
            return f.name
        if not password:
            raise ValueError("ไฟล์ PDF นี้ถูกล็อก กรุณาใส่รหัสผ่าน PDF")
        if reader.decrypt(password) == 0:
            raise ValueError("รหัสผ่าน PDF ไม่ถูกต้อง")
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        writer.write(f)
        return f.name


def call_typhoon_ocr_single(
    file_path: str,
    api_key: str,
    model: str,
    task_type: str,
    max_tokens: int,
    temperature: float,
    top_p: float,
    repetition_penalty: float,
    pages_json: Optional[str] = None,
) -> tuple[str, list[str]]:
    data = {
        "model": model,
        "task_type": task_type,
        "max_tokens": str(max_tokens),
        "temperature": str(temperature),
        "top_p": str(top_p),
        "repetition_penalty": str(repetition_penalty),
    }
    if pages_json:
        data["pages"] = pages_json
    headers = {"Authorization": f"Bearer {api_key}"}
    with open(file_path, "rb") as f:
        resp = requests.post(
            TYPHOON_OCR_URL,
            files={"file": f},
            data=data,
            headers=headers,
            timeout=180,
        )
    if resp.status_code != 200:
        raise RuntimeError(f"Typhoon OCR API error {resp.status_code}: {resp.text}")
    result = resp.json()
    extracted = []
    per_page = []
    for pr in result.get("results", []):
        if pr.get("success") and pr.get("message"):
            content = pr["message"]["choices"][0]["message"]["content"]
            try:
                parsed = json.loads(content)
                text = parsed.get("natural_text", content)
            except json.JSONDecodeError:
                text = content
            extracted.append(text)
            per_page.append(text)
        else:
            err = pr.get("error", "Unknown error")
            extracted.append(f"[ERROR] {err}")
            per_page.append(f"[ERROR] {err}")
    return "\n\n".join(extracted), per_page


def _extract_native_text(file_path: str, pages: Optional[list[int]] = None) -> tuple[str, list[str]]:
    """Extract text from PDF natively (no OCR). เร็วกว่าเมื่อ PDF มี text layer."""
    reader = PdfReader(file_path)
    total = len(reader.pages)
    target_pages = pages if pages else list(range(1, total + 1))
    per_page: list[str] = []
    for p in target_pages:
        if 1 <= p <= total:
            text = reader.pages[p - 1].extract_text() or ""
            per_page.append(text)
    merged = "\n\n".join(per_page)
    return merged, per_page


def run_omoda_scan(
    *,
    uploaded_bytes: bytes,
    pdf_password: str = "",
    api_key: str = "",
    model: str = "typhoon-ocr",
    task_type: str = "default",
    max_tokens: int = 16384,
    temperature: float = 0.1,
    top_p: float = 0.6,
    repetition_penalty: float = 1.2,
    pages_raw: str = "",
) -> dict[str, Any]:
    """
    สแกน OMODA Tax Invoice - เร็วขึ้นโดยลอง Native PDF ก่อน (ไม่เรียก API)
    ถ้าได้ข้อมูลครบให้ใช้เลย ถ้าไม่ครบค่อยใช้ Typhoon OCR
    """
    start = time.perf_counter()
    temp_path = ""
    try:
        temp_path = save_unlocked_pdf(uploaded_bytes, pdf_password or None)
        pages = parse_pages_input(pages_raw)
        if pages is None:
            page_count = get_pdf_page_count(temp_path)
            pages = list(range(1, page_count + 1))

        # Step 1: ลอง Native PDF extraction ก่อน (เร็วมาก ไม่ต้องเรียก API)
        native_text, native_per_page = _extract_native_text(temp_path, pages)
        tax_rows_native = extract_tax_invoice_rows_from_result({
            "extracted_text": native_text,
            "page_texts": native_per_page,
        })

        # ถ้าได้ข้อมูลครบ (มี tax_id หรือ invoice_no) ให้ใช้เลย - เร็วกว่า
        has_valid_data = any(
            (r.get("เลขที่ประจำตัวผู้เสียภาษี TaxID") or r.get("เลขที่ใบกำกับภาษี Tax Invoice"))
            for r in tax_rows_native
        )
        if has_valid_data and tax_rows_native:
            elapsed = round(time.perf_counter() - start, 2)
            return {
                "success": True,
                "extracted_text": native_text,
                "page_texts": native_per_page,
                "tax_invoice_rows": tax_rows_native,
                "elapsed_seconds": elapsed,
                "total_pages": len(native_per_page),
                "method": "native",
            }

        # Step 2: Fallback - ใช้ Typhoon OCR (สำหรับ PDF สแกน/ไม่มี text layer)
        merged_text, per_page = call_typhoon_ocr_single(
            file_path=temp_path,
            api_key=api_key,
            model=model,
            task_type=task_type,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            repetition_penalty=repetition_penalty,
            pages_json=json.dumps(pages),
        )
        tax_rows = extract_tax_invoice_rows_from_result({
            "extracted_text": merged_text,
            "page_texts": per_page,
        })
        elapsed = round(time.perf_counter() - start, 2)
        return {
            "success": True,
            "extracted_text": merged_text,
            "page_texts": per_page,
            "tax_invoice_rows": tax_rows,
            "elapsed_seconds": elapsed,
            "total_pages": len(per_page),
            "method": "ocr",
        }
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass


def run_omoda_scan_multi(
    *,
    uploaded_files: list[tuple[bytes, str]],
    pdf_password: str = "",
    api_key: str = "",
    model: str = "typhoon-ocr",
    task_type: str = "default",
    max_tokens: int = 16384,
    temperature: float = 0.1,
    top_p: float = 0.6,
    repetition_penalty: float = 1.2,
    pages_raw: str = "",
    max_workers: int = 3,
) -> dict[str, Any]:
    """
    Scan multiple OMODA Tax Invoice PDFs - ประมวลผลหลายไฟล์แบบขนาน (เร็วขึ้น)
    """
    if not uploaded_files:
        raise ValueError("กรุณาเลือกไฟล์ PDF ก่อน")

    all_tax_rows: list[dict[str, str]] = []
    all_extracted_texts: list[str] = []
    total_pages = 0
    total_elapsed = 0.0

    def _scan_one(item: tuple[bytes, str]) -> dict[str, Any]:
        return run_omoda_scan(
            uploaded_bytes=item[0],
            pdf_password=pdf_password,
            api_key=api_key,
            model=model,
            task_type=task_type,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            repetition_penalty=repetition_penalty,
            pages_raw=pages_raw,
        )

    wall_start = time.perf_counter()
    workers = min(max_workers, len(uploaded_files))
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(_scan_one, f): f for f in uploaded_files}
        for future in as_completed(futures):
            result = future.result()
            all_tax_rows.extend(result.get("tax_invoice_rows", []) or [])
            all_extracted_texts.append(result.get("extracted_text", "") or "")
            total_pages += result.get("total_pages", 0)
            total_elapsed += float(result.get("elapsed_seconds", 0))
    wall_elapsed = round(time.perf_counter() - wall_start, 2)

    # Deduplicate tax rows by key fields
    seen: set[tuple] = set()
    unique_rows: list[dict[str, str]] = []
    for row in all_tax_rows:
        key = (
            row.get("บริษัท", ""),
            row.get("เลขที่ประจำตัวผู้เสียภาษี TaxID", ""),
            row.get("เลขที่ใบกำกับภาษี Tax Invoice", ""),
            row.get("วันที่ Date", ""),
        )
        if key in seen:
            continue
        seen.add(key)
        unique_rows.append(row)

    return {
        "success": True,
        "extracted_text": "\n\n--- ไฟล์ถัดไป ---\n\n".join(all_extracted_texts),
        "page_texts": [],
        "tax_invoice_rows": unique_rows,
        "elapsed_seconds": wall_elapsed,
        "total_pages": total_pages,
        "files_processed": len(uploaded_files),
    }

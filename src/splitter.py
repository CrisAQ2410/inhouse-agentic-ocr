"""
PDF Page Slicing and Preprocessing Utility.
Handles page extraction, chunking, and metadata inspection to support long documents.
"""
import os
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any
from pypdf import PdfReader, PdfWriter
import hashlib

def get_pdf_info(pdf_path: Path) -> Dict[str, Any]:
    """Retrieve metadata and total page count of a PDF file."""
    reader = PdfReader(str(pdf_path))
    file_size_mb = os.path.getsize(pdf_path) / (1024 * 1024)
    return {
        "file_path": str(pdf_path),
        "file_name": pdf_path.name,
        "total_pages": len(reader.pages),
        "file_size_mb": round(file_size_mb, 2),
        "is_encrypted": reader.is_encrypted
    }

def parse_page_ranges(range_str: str, total_pages: int) -> List[int]:
    """
    Parse a human-friendly page range string into 0-indexed page indices.
    Examples:
        '1-3' -> [0, 1, 2]
        '1,3,5' -> [0, 2, 4]
        '1-3,5-7' -> [0, 1, 2, 4, 5, 6]
        '10-' -> [9, 10, ... total_pages - 1]
        'first:5' -> [0, 1, 2, 3, 4]
    """
    if not range_str or range_str.strip() == "":
        return list(range(total_pages))
    
    range_str = range_str.strip().lower()
    
    if range_str.startswith("first:"):
        n = int(range_str.split(":")[1])
        return list(range(min(n, total_pages)))
    
    indices = set()
    parts = [p.strip() for p in range_str.split(",") if p.strip()]
    
    for part in parts:
        if "-" in part:
            start_str, end_str = part.split("-", 1)
            start_idx = int(start_str) - 1 if start_str else 0
            end_idx = int(end_str) - 1 if end_str else total_pages - 1
            
            # Boundary checks
            start_idx = max(0, min(start_idx, total_pages - 1))
            end_idx = max(0, min(end_idx, total_pages - 1))
            
            if start_idx <= end_idx:
                for idx in range(start_idx, end_idx + 1):
                    indices.add(idx)
        else:
            page_num = int(part)
            idx = page_num - 1
            if 0 <= idx < total_pages:
                indices.add(idx)
                
    return sorted(list(indices))

def slice_pdf(
    input_path: Path,
    output_path: Path,
    page_indices: List[int]
) -> Path:
    """Extract specified page indices from input PDF and write to output_path."""
    reader = PdfReader(str(input_path))
    writer = PdfWriter()
    
    for idx in page_indices:
        if 0 <= idx < len(reader.pages):
            writer.add_page(reader.pages[idx])
            
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f_out:
        writer.write(f_out)
        
    return output_path

def get_sliced_pdf(
    input_path: Path,
    page_range: Optional[str] = None,
    max_pages: Optional[int] = None,
    cache_dir: Optional[Path] = None
) -> Tuple[Path, Dict[str, Any]]:
    """
    Get or create a sliced PDF based on page_range or max_pages.
    If full document is requested and within limits, returns original file.
    
    Returns:
        (path_to_use, slice_metadata)
    """
    info = get_pdf_info(input_path)
    total_pages = info["total_pages"]
    
    if page_range:
        target_indices = parse_page_ranges(page_range, total_pages)
    elif max_pages and total_pages > max_pages:
        target_indices = list(range(min(max_pages, total_pages)))
    else:
        target_indices = list(range(total_pages))
        
    is_sliced = len(target_indices) < total_pages
    
    metadata = {
        **info,
        "selected_indices": target_indices,
        "selected_pages_1based": [i + 1 for i in target_indices],
        "selected_page_count": len(target_indices),
        "is_sliced": is_sliced,
        "page_range_expr": page_range if page_range else (f"1-{len(target_indices)}" if is_sliced else "all")
    }
    
    if not is_sliced:
        return input_path, metadata
        
    # Generate cached slice filename
    cache_folder = cache_dir or input_path.parent / ".cache_slices"
    cache_folder.mkdir(parents=True, exist_ok=True)
    
    hash_key = hashlib.md5(f"{input_path.stem}_{metadata['page_range_expr']}".encode()).hexdigest()[:8]
    sliced_filename = f"{input_path.stem}_p{min(target_indices)+1}to{max(target_indices)+1}_{hash_key}.pdf"
    sliced_path = cache_folder / sliced_filename
    
    if not sliced_path.exists():
        slice_pdf(input_path, sliced_path, target_indices)
        
    metadata["sliced_file_path"] = str(sliced_path)
    metadata["sliced_file_size_mb"] = round(os.path.getsize(sliced_path) / (1024 * 1024), 2)
    return sliced_path, metadata

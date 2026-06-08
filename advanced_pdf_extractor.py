"""
Advanced PDF Text Extractor
Handles all types of PDFs including text, images, scanned documents, and mixed content
"""

import io
import os
import tempfile
import logging
from typing import Optional, List, Tuple
from PIL import Image
import PyPDF2
import fitz  # PyMuPDF

# Configure logging
logger = logging.getLogger(__name__)

class AdvancedPDFExtractor:
    """Advanced PDF text extractor with OCR capabilities"""
    
    def __init__(self):
        self.ocr_available = self._check_ocr_availability()
        self.fallback_methods = [
            self._extract_with_pymupdf,
            self._extract_with_pypdf2,
            self._extract_with_ocr
        ]
    
    def _check_ocr_availability(self) -> bool:
        """Check if OCR libraries are available"""
        try:
            import pytesseract
            # Test if tesseract is actually installed and accessible
            try:
                pytesseract.get_tesseract_version()
                return True
            except pytesseract.TesseractNotFoundError:
                logger.warning("Tesseract OCR library installed but Tesseract executable not found in PATH")
                return False
        except ImportError:
            logger.warning("Tesseract OCR not available. Install with: pip install pytesseract")
            return False
    
    def extract_text(self, pdf_file) -> Tuple[str, str]:
        """
        Extract text from PDF file using multiple methods
        Returns: (extracted_text, extraction_method_used)
        """
        try:
            # Reset file pointer
            pdf_file.seek(0)
            
            # Try different extraction methods
            for method in self.fallback_methods:
                try:
                    text, method_name = method(pdf_file)
                    if text and len(text.strip()) > 50:  # Minimum meaningful text
                        logger.info(f"Successfully extracted text using {method_name}")
                        return text, method_name
                    elif text and len(text.strip()) > 10:  # Accept shorter text for OCR
                        logger.info(f"Extracted shorter text using {method_name}")
                        return text, method_name
                except Exception as e:
                    logger.warning(f"Method {method.__name__} failed: {e}")
                    continue
            
            # If all methods fail, try to provide helpful error message
            if not self.ocr_available:
                return ("📄 **PDF Processing**: Text extraction limited. This appears to be an image-based or scanned PDF. " +
                        "🔧 **Quick Setup**: Run 'python ocr_setup_assistant.py' for automatic OCR installation. " +
                        "📋 **Manual Setup**: See OCR_SETUP_GUIDE.md for detailed instructions. " +
                        "✅ **Text-Based PDFs**: Will work perfectly with current setup."), "no_ocr_available"
            else:
                return ("Unable to extract text from PDF. The PDF may be corrupted, password-protected, " +
                        "or contain only non-extractable content."), "failed"
            
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            return f"PDF extraction error: {str(e)}", "error"
    
    def _extract_with_pymupdf(self, pdf_file) -> Tuple[str, str]:
        """Extract text using PyMuPDF (most reliable for mixed content)"""
        try:
            pdf_file.seek(0)
            pdf_document = fitz.open(stream=pdf_file.read(), filetype="pdf")
            text_content = ""
            
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                
                # Extract text
                page_text = page.get_text()
                text_content += page_text + "\n"
                
                # If no text found, this might be an image-only page
                if len(page_text.strip()) < 10:
                    logger.info(f"Page {page_num} appears to be image-based")
            
            pdf_document.close()
            
            if len(text_content.strip()) > 50:
                return text_content, "PyMuPDF"
            else:
                return "", "PyMuPDF_no_text"
                
        except Exception as e:
            logger.error(f"PyMuPDF extraction failed: {e}")
            raise
    
    def _extract_with_pypdf2(self, pdf_file) -> Tuple[str, str]:
        """Extract text using PyPDF2 (basic method)"""
        try:
            pdf_file.seek(0)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            text_content = ""
            
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text_content += page.extract_text() + "\n"
            
            if len(text_content.strip()) > 50:
                return text_content, "PyPDF2"
            else:
                return "", "PyPDF2_no_text"
                
        except Exception as e:
            logger.error(f"PyPDF2 extraction failed: {e}")
            raise
    
    def _extract_with_ocr(self, pdf_file) -> Tuple[str, str]:
        """Extract text using OCR for image-based PDFs with enhanced processing"""
        if not self.ocr_available:
            return "", "OCR_not_available"
        
        try:
            import pytesseract
            from PIL import Image, ImageEnhance, ImageFilter
            pdf_file.seek(0)
            pdf_document = fitz.open(stream=pdf_file.read(), filetype="pdf")
            text_content = ""
            
            logger.info(f"Starting OCR extraction for {pdf_document.page_count} pages")
            
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                
                try:
                    # Convert page to image with higher resolution for better OCR
                    pix = page.get_pixmap(matrix=fitz.Matrix(3, 3))  # 3x zoom for better OCR
                    img_data = pix.tobytes("png")
                    
                    # Convert to PIL Image
                    image = Image.open(io.BytesIO(img_data))
                    
                    # Preprocess image for better OCR results
                    # Convert to grayscale
                    if image.mode != 'L':
                        image = image.convert('L')
                    
                    # Enhance contrast
                    enhancer = ImageEnhance.Contrast(image)
                    image = enhancer.enhance(2.0)
                    
                    # Apply sharpening filter
                    image = image.filter(ImageFilter.SHARPEN)
                    
                    # Try multiple OCR configurations for different text types
                    ocr_configs = [
                        # Standard configuration
                        '--oem 3 --psm 6',
                        # Single column block of text
                        '--oem 3 --psm 4',
                        # Sparse text with single column
                        '--oem 3 --psm 6',
                        # Treat image as single text line
                        '--oem 3 --psm 7',
                        # Dense text with multiple columns
                        '--oem 3 --psm 3'
                    ]
                    
                    best_text = ""
                    best_length = 0
                    
                    for config in ocr_configs:
                        try:
                            page_text = pytesseract.image_to_string(image, config=config)
                            if len(page_text.strip()) > best_length:
                                best_text = page_text
                                best_length = len(page_text.strip())
                        except Exception as e:
                            logger.warning(f"OCR config {config} failed: {e}")
                            continue
                    
                    page_text = best_text
                    text_content += page_text + "\n"
                    
                    logger.info(f"Page {page_num + 1}: Extracted {len(page_text.strip())} characters")
                    
                except Exception as e:
                    logger.error(f"OCR failed for page {page_num + 1}: {e}")
                    text_content += f"[OCR Error on page {page_num + 1}]\n"
                    continue
            
            pdf_document.close()
            
            # Clean up the extracted text
            text_content = self._clean_ocr_text(text_content)
            
            if len(text_content.strip()) > 10:
                logger.info(f"OCR extraction successful: {len(text_content)} characters total")
                return text_content, "OCR_Tesseract"
            else:
                logger.warning("OCR extraction resulted in minimal text")
                return text_content, "OCR_minimal_text"
                
        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            return f"OCR Error: {str(e)}", "OCR_error"
    
    def _clean_ocr_text(self, text: str) -> str:
        """Clean up OCR extracted text"""
        import re
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common OCR artifacts
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)\[\]\{\}\"\'\/\\]', '', text)
        
        # Fix common OCR mistakes
        text = text.replace('  ', ' ')
        text = text.replace('\n ', '\n')
        text = text.replace(' \n', '\n')
        
        # Remove empty lines
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        text = '\n'.join(lines)
        
        return text.strip()
    
    def _extract_images_with_ocr(self, pdf_file) -> Tuple[str, str]:
        """Extract text specifically from images in PDF"""
        if not self.ocr_available:
            return "", "OCR_not_available"
        
        try:
            import pytesseract
            pdf_file.seek(0)
            pdf_document = fitz.open(stream=pdf_file.read(), filetype="pdf")
            text_content = ""
            
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                
                # Get all images on the page
                image_list = page.get_images()
                
                if image_list:
                    for img_index, img in enumerate(image_list):
                        # Get image data
                        xref = img[0]
                        pix = fitz.Pixmap(pdf_document, xref)
                        
                        if pix.n - pix.alpha < 4:  # Skip if CMYK
                            img_data = pix.tobytes("png")
                            image = Image.open(io.BytesIO(img_data))
                            
                            # Perform OCR
                            page_text = pytesseract.image_to_string(image)
                            text_content += f"Page {page_num} Image {img_index + 1}:\n{page_text}\n"
                        
                        pix = None
            
            pdf_document.close()
            
            if len(text_content.strip()) > 10:
                return text_content, "OCR_Images"
            else:
                return "", "OCR_no_images"
                
        except Exception as e:
            logger.error(f"Image OCR extraction failed: {e}")
            raise
    
    def get_pdf_info(self, pdf_file) -> dict:
        """Get information about the PDF file"""
        try:
            pdf_file.seek(0)
            pdf_document = fitz.open(stream=pdf_file.read(), filetype="pdf")
            
            info = {
                "page_count": pdf_document.page_count,
                "metadata": pdf_document.metadata,
                "is_encrypted": pdf_document.is_encrypted,
                "has_images": False,
                "estimated_text_content": 0
            }
            
            # Check if pages contain images
            for page_num in range(min(pdf_document.page_count, 5)):  # Check first 5 pages
                page = pdf_document[page_num]
                text = page.get_text()
                info["estimated_text_content"] += len(text)
                
                if page.get_images():
                    info["has_images"] = True
                    break
            
            pdf_document.close()
            return info
            
        except Exception as e:
            logger.error(f"PDF info extraction failed: {e}")
            return {"error": str(e)}

# Create global instance
advanced_pdf_extractor = AdvancedPDFExtractor()

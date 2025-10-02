"""
Enhanced ID Card Generation Service for Ethiopian Digital Identity Platform
Generates professional government-issued ID cards with front and back sides.
"""
import io
import os
import qrcode
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Table, TableStyle
from reportlab.lib import colors
import base64
from PIL import Image


class IDCardService:
    """Service for generating Ethiopian Digital ID Cards with front and back"""
    
    # Ethiopian flag colors
    ETHIOPIAN_GREEN = HexColor('#078930')
    ETHIOPIAN_YELLOW = HexColor('#FCDD09')
    ETHIOPIAN_RED = HexColor('#DA121A')
    ETHIOPIAN_BLUE = HexColor('#0F47AF')
    
    def __init__(self):
        """Initialize ID Card Service"""
        self.card_width = 3.375 * inch  # Standard ID card width (CR80)
        self.card_height = 2.125 * inch  # Standard ID card height
        
    def generate_qr_code(self, data: str) -> io.BytesIO:
        """Generate QR code for the given data"""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=2,
        )
        qr.add_data(data)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        img_io = io.BytesIO()
        img.save(img_io, 'PNG')
        img_io.seek(0)
        
        return img_io
    
    def process_photo(self, photo_base64: str) -> io.BytesIO:
        """Process base64 photo for ID card"""
        if ',' in photo_base64:
            photo_base64 = photo_base64.split(',')[1]
        
        photo_bytes = base64.b64decode(photo_base64)
        img = Image.open(io.BytesIO(photo_bytes))
        img = img.resize((int(1.2 * 150), int(1.5 * 150)), Image.Resampling.LANCZOS)
        
        img_io = io.BytesIO()
        img.save(img_io, format='PNG')
        img_io.seek(0)
        
        return img_io
    
    def generate_id_card_front(self, c: canvas.Canvas, user_data: dict, x_start: float, y_start: float):
        """Generate the front side of the ID card"""
        
        # Draw card border with rounded corners effect
        c.setStrokeColor(self.ETHIOPIAN_BLUE)
        c.setLineWidth(2)
        c.rect(x_start, y_start, self.card_width, self.card_height, stroke=1, fill=0)
        
        # Draw Ethiopian flag strip at top
        flag_height = 0.15 * inch
        flag_width = self.card_width / 3
        
        c.setFillColor(self.ETHIOPIAN_GREEN)
        c.rect(x_start, y_start + self.card_height - flag_height, flag_width, flag_height, stroke=0, fill=1)
        
        c.setFillColor(self.ETHIOPIAN_YELLOW)
        c.rect(x_start + flag_width, y_start + self.card_height - flag_height, flag_width, flag_height, stroke=0, fill=1)
        
        c.setFillColor(self.ETHIOPIAN_RED)
        c.rect(x_start + 2 * flag_width, y_start + self.card_height - flag_height, flag_width, flag_height, stroke=0, fill=1)
        
        # Header
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(
            x_start + self.card_width / 2,
            y_start + self.card_height - flag_height - 0.2 * inch,
            "FEDERAL REPUBLIC OF ETHIOPIA"
        )
        c.setFont("Helvetica", 7)
        c.drawCentredString(
            x_start + self.card_width / 2,
            y_start + self.card_height - flag_height - 0.32 * inch,
            "NATIONAL IDENTITY CARD"
        )
        
        # Photo section (left side)
        photo_x = x_start + 0.12 * inch
        photo_y = y_start + 0.25 * inch
        photo_width = 0.9 * inch
        photo_height = 1.1 * inch
        
        try:
            if user_data.get('photo'):
                photo_io = self.process_photo(user_data['photo'])
                c.drawImage(ImageReader(photo_io), photo_x, photo_y, 
                           width=photo_width, height=photo_height, 
                           preserveAspectRatio=True, mask='auto')
                # Photo border
                c.setStrokeColor(colors.grey)
                c.setLineWidth(1)
                c.rect(photo_x, photo_y, photo_width, photo_height)
        except Exception as e:
            print(f"Error processing photo: {e}")
            c.setStrokeColor(colors.grey)
            c.rect(photo_x, photo_y, photo_width, photo_height)
        
        # Details section (right side)
        details_x = x_start + 1.15 * inch
        details_y = y_start + 1.3 * inch
        line_height = 0.13 * inch
        
        c.setFont("Helvetica-Bold", 7)
        c.setFillColor(colors.black)
        
        # Full Name (larger, prominent)
        c.setFont("Helvetica-Bold", 9)
        full_name = user_data.get('full_name', 'N/A')
        if len(full_name) > 22:
            full_name = full_name[:22] + "..."
        c.drawString(details_x, details_y, full_name.upper())
        details_y -= line_height + 0.05 * inch
        
        # ID Card Number
        c.setFont("Helvetica-Bold", 6)
        c.setFillColor(self.ETHIOPIAN_BLUE)
        c.drawString(details_x, details_y, "ID Number:")
        c.setFont("Helvetica", 6)
        c.setFillColor(colors.black)
        c.drawString(details_x + 0.5 * inch, details_y, user_data.get('id_card_number', 'N/A'))
        details_y -= line_height
        
        # Date of Birth
        c.setFont("Helvetica-Bold", 6)
        c.drawString(details_x, details_y, "Date of Birth:")
        c.setFont("Helvetica", 6)
        c.drawString(details_x + 0.6 * inch, details_y, user_data.get('dob', 'N/A'))
        details_y -= line_height
        
        # Gender & Blood Type (side by side)
        c.setFont("Helvetica-Bold", 6)
        c.drawString(details_x, details_y, "Gender:")
        c.setFont("Helvetica", 6)
        c.drawString(details_x + 0.4 * inch, details_y, user_data.get('gender', 'N/A'))
        
        c.setFont("Helvetica-Bold", 6)
        c.drawString(details_x + 0.9 * inch, details_y, "Blood:")
        c.setFont("Helvetica", 6)
        c.drawString(details_x + 1.2 * inch, details_y, user_data.get('blood_type', 'N/A'))
        details_y -= line_height
        
        # Height & Eye Color
        c.setFont("Helvetica-Bold", 6)
        c.drawString(details_x, details_y, "Height:")
        c.setFont("Helvetica", 6)
        height_val = f"{user_data.get('height', 'N/A')} cm" if user_data.get('height') else 'N/A'
        c.drawString(details_x + 0.4 * inch, details_y, height_val)
        
        c.setFont("Helvetica-Bold", 6)
        c.drawString(details_x + 0.9 * inch, details_y, "Eyes:")
        c.setFont("Helvetica", 6)
        c.drawString(details_x + 1.2 * inch, details_y, user_data.get('eye_color', 'N/A'))
        details_y -= line_height
        
        # Nationality
        c.setFont("Helvetica-Bold", 6)
        c.drawString(details_x, details_y, "Nationality:")
        c.setFont("Helvetica", 6)
        c.drawString(details_x + 0.6 * inch, details_y, user_data.get('nationality', 'Ethiopian'))
        details_y -= line_height
        
        # Issue & Expiry Dates
        c.setFont("Helvetica-Bold", 6)
        c.drawString(details_x, details_y, "Issued:")
        c.setFont("Helvetica", 6)
        c.drawString(details_x + 0.4 * inch, details_y, user_data.get('issue_date', 'N/A'))
        
        c.setFont("Helvetica-Bold", 6)
        c.drawString(details_x + 0.9 * inch, details_y, "Expires:")
        c.setFont("Helvetica", 6)
        c.drawString(details_x + 1.3 * inch, details_y, user_data.get('expiry_date', 'N/A'))
        
        # QR Code (bottom right) - Algorand DID
        qr_data = f"ETH-DID:{user_data.get('national_id')}|ALGO:{user_data.get('algorand_address', 'N/A')}"
        qr_io = self.generate_qr_code(qr_data)
        
        qr_size = 0.55 * inch
        qr_x = x_start + self.card_width - qr_size - 0.12 * inch
        qr_y = y_start + 0.25 * inch
        
        c.drawImage(ImageReader(qr_io), qr_x, qr_y, 
                   width=qr_size, height=qr_size, 
                   preserveAspectRatio=True, mask='auto')
        
        # Small text under QR
        c.setFont("Helvetica", 5)
        c.setFillColor(colors.grey)
        c.drawCentredString(qr_x + qr_size/2, y_start + 0.15 * inch, "Blockchain")
    
    def generate_id_card_back(self, c: canvas.Canvas, user_data: dict, x_start: float, y_start: float):
        """Generate the back side of the ID card"""
        
        # Draw card border
        c.setStrokeColor(self.ETHIOPIAN_BLUE)
        c.setLineWidth(2)
        c.rect(x_start, y_start, self.card_width, self.card_height, stroke=1, fill=0)
        
        # Light background gradient effect (simplified)
        c.setFillColor(HexColor('#F8F9FA'))
        c.rect(x_start + 2, y_start + 2, self.card_width - 4, self.card_height - 4, stroke=0, fill=1)
        
        # Header
        c.setFillColor(self.ETHIOPIAN_BLUE)
        c.setFont("Helvetica-Bold", 8)
        c.drawCentredString(
            x_start + self.card_width / 2,
            y_start + self.card_height - 0.25 * inch,
            "IMPORTANT INFORMATION"
        )
        
        # Divider line
        c.setStrokeColor(self.ETHIOPIAN_BLUE)
        c.setLineWidth(0.5)
        c.line(x_start + 0.2 * inch, y_start + self.card_height - 0.35 * inch,
               x_start + self.card_width - 0.2 * inch, y_start + self.card_height - 0.35 * inch)
        
        # Address section
        addr_y = y_start + self.card_height - 0.55 * inch
        c.setFont("Helvetica-Bold", 6)
        c.setFillColor(colors.black)
        c.drawString(x_start + 0.15 * inch, addr_y, "Residential Address:")
        
        c.setFont("Helvetica", 6)
        address = user_data.get('residential_address', 'Not provided')
        if len(address) > 60:
            # Split long address
            addr_lines = [address[i:i+30] for i in range(0, len(address), 30)]
            for i, line in enumerate(addr_lines[:2]):  # Max 2 lines
                c.drawString(x_start + 0.15 * inch, addr_y - (0.1 * inch * (i+1)), line)
        else:
            c.drawString(x_start + 0.15 * inch, addr_y - 0.1 * inch, address)
        
        # Emergency Contact
        emerg_y = addr_y - 0.35 * inch
        c.setFont("Helvetica-Bold", 6)
        c.drawString(x_start + 0.15 * inch, emerg_y, "Emergency Contact:")
        
        c.setFont("Helvetica", 6)
        emergency = user_data.get('emergency_contact', 'Not provided')
        c.drawString(x_start + 0.15 * inch, emerg_y - 0.1 * inch, emergency)
        
        # Blockchain verification section
        blockchain_y = y_start + 0.65 * inch
        c.setFont("Helvetica-Bold", 6)
        c.drawString(x_start + 0.15 * inch, blockchain_y, "Blockchain Verification:")
        
        c.setFont("Helvetica", 5)
        c.setFillColor(colors.grey)
        c.drawString(x_start + 0.15 * inch, blockchain_y - 0.1 * inch, "Algorand TX ID:")
        
        c.setFont("Helvetica", 5)
        tx_id = user_data.get('blockchain_tx_id', 'Pending')
        if len(tx_id) > 35:
            tx_id = tx_id[:35] + "..."
        c.drawString(x_start + 0.15 * inch, blockchain_y - 0.18 * inch, tx_id)
        
        # Verification QR Code (links to verification page)
        verify_url = f"https://digitalid.gov.et/verify/{user_data.get('national_id', '')}"
        qr_verify_io = self.generate_qr_code(verify_url)
        
        qr_size = 0.7 * inch
        qr_x = x_start + self.card_width - qr_size - 0.15 * inch
        qr_y = y_start + 0.5 * inch
        
        c.drawImage(ImageReader(qr_verify_io), qr_x, qr_y, 
                   width=qr_size, height=qr_size, 
                   preserveAspectRatio=True, mask='auto')
        
        c.setFont("Helvetica", 5)
        c.setFillColor(colors.grey)
        c.drawCentredString(qr_x + qr_size/2, y_start + 0.35 * inch, "Scan to Verify")
        
        # Signature strip
        sig_y = y_start + 0.2 * inch
        c.setStrokeColor(colors.grey)
        c.setLineWidth(0.5)
        c.line(x_start + 0.15 * inch, sig_y, x_start + 1.8 * inch, sig_y)
        
        c.setFont("Helvetica", 5)
        c.setFillColor(colors.grey)
        c.drawString(x_start + 0.15 * inch, sig_y - 0.1 * inch, "Cardholder Signature")
        
        # Footer disclaimer
        c.setFont("Helvetica", 4)
        c.setFillColor(colors.grey)
        c.drawCentredString(
            x_start + self.card_width / 2,
            y_start + 0.08 * inch,
            "This card remains property of the Federal Democratic Republic of Ethiopia"
        )
    
    def generate_id_card(self, user_data: dict) -> io.BytesIO:
        """
        Generate a complete ID card PDF with front and back sides
        
        Args:
            user_data: Dictionary containing all user information
            
        Returns:
            BytesIO: Generated PDF with both sides
        """
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        
        page_width, page_height = letter
        
        # Page 1: Front side (centered)
        x_start = (page_width - self.card_width) / 2
        y_start = (page_height - self.card_height) / 2
        
        # Title
        c.setFont("Helvetica-Bold", 14)
        c.setFillColor(colors.black)
        c.drawCentredString(page_width / 2, y_start + self.card_height + 0.5 * inch, "FRONT SIDE")
        
        self.generate_id_card_front(c, user_data, x_start, y_start)
        
        c.showPage()
        
        # Page 2: Back side (centered)
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(page_width / 2, y_start + self.card_height + 0.5 * inch, "BACK SIDE")
        
        self.generate_id_card_back(c, user_data, x_start, y_start)
        
        c.showPage()
        c.save()
        
        buffer.seek(0)
        return buffer


# Singleton instance
id_card_service = IDCardService() 
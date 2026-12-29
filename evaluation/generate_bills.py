"""
Synthetic Bill Generator for OCR Evaluation
Generates 15 labeled bill images (5 English, 5 Hindi, 5 Marathi) with ground truth.

NOTE: Uses Pillow's default font. Real Devanagari rendering needs proper TTF fonts.
      This script produces readable synthetic images for testing, not production-quality typography.
"""

from PIL import Image, ImageDraw, ImageFont
import os
import json
import random

# Image settings
WIDTH, HEIGHT = 600, 900
BG_COLOR = (255, 255, 255)
TEXT_COLOR = (20, 20, 20)
ACCENT = (60, 60, 60)

# Fixed GSTIN for all synthetic bills
GSTIN = "27AABCU9603R1ZM"


def add_noise(img, amount=5):
    """Add slight noise so images are not perfectly clean."""
    pixels = img.load()
    w, h = img.size
    for _ in range(w * h // 20):
        x, y = random.randint(0, w-1), random.randint(0, h-1)
        v = random.randint(-amount, amount)
        r, g, b = pixels[x, y]
        pixels[x, y] = (max(0, min(255, r+v)), max(0, min(255, g+v)), max(0, min(255, b+v)))
    return img


def draw_bill_lines(draw, font, lines, start_y=30):
    """Draw lines of text with consistent spacing."""
    y = start_y
    for line in lines:
        draw.text((30, y), line, font=font, fill=TEXT_COLOR)
        y += 22
    return y


def save_bill(image, path):
    """Add noise and save as JPEG."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image = add_noise(image)
    image.save(path, 'JPEG', quality=92)


def format_rupees(paise):
    """Convert paise to rupees display string."""
    return f"Rs. {paise/100:.2f}"


def calculate_totals(items):
    """
    Calculate subtotal, taxes, and total from items.
    items: list of (qty, rate_paise) tuples
    Returns: (subtotal_paise, cgst_paise, sgst_paise, total_paise)
    """
    subtotal_paise = sum(round(qty * rate_paise) for qty, rate_paise in items)
    cgst_paise = round(subtotal_paise * 0.05)
    sgst_paise = round(subtotal_paise * 0.05)
    total_paise = subtotal_paise + cgst_paise + sgst_paise
    return subtotal_paise, cgst_paise, sgst_paise, total_paise


def generate_english_bills():
    """Generate 5 English bills."""
    bills_data = [
        {
            "filename": "sample_en_001.jpg",
            "shop_name": "Green Mart",
            "invoice_number": "INV-2024-001",
            "date": "15/03/2024",
            "invoice_date": "2024-03-15",
            "items": [
                ("Rice (Basmati)", 10.0, "kg", 4500, "Rice Basmati 10kg @ Rs.45/kg"),
                ("Wheat Flour", 5.0, "kg", 3000, "Wheat Flour 5kg @ Rs.30/kg"),
                ("Mustard Oil", 2.0, "L", 12000, "Mustard Oil 2L @ Rs.120/L"),
            ]
        },
        {
            "filename": "sample_en_002.jpg",
            "shop_name": "Sunrise Stores",
            "invoice_number": "INV-2024-002",
            "date": "16/03/2024",
            "invoice_date": "2024-03-16",
            "items": [
                ("Sugar", 5.0, "kg", 4200, "Sugar 5kg @ Rs.42/kg"),
                ("Salt", 2.0, "kg", 1800, "Salt 2kg @ Rs.18/kg"),
                ("Tea Leaves", 1.0, "500g", 9000, "Tea Leaves 500g @ Rs.90/500g"),
            ]
        },
        {
            "filename": "sample_en_003.jpg",
            "shop_name": "City General Store",
            "invoice_number": "INV-2024-003",
            "date": "17/03/2024",
            "invoice_date": "2024-03-17",
            "items": [
                ("Soap (bar)", 4.0, "pcs", 3500, "Soap (bar) 4pcs @ Rs.35/pc"),
                ("Detergent", 1.0, "kg", 8500, "Detergent 1kg @ Rs.85/kg"),
                ("Toothpaste", 2.0, "pcs", 5500, "Toothpaste 2pcs @ Rs.55/pc"),
            ]
        },
        {
            "filename": "sample_en_004.jpg",
            "shop_name": "Laxmi Traders",
            "invoice_number": "INV-2024-004",
            "date": "18/03/2024",
            "invoice_date": "2024-03-18",
            "items": [
                ("Chana Dal", 2.0, "kg", 9500, "Chana Dal 2kg @ Rs.95/kg"),
                ("Moong Dal", 1.0, "kg", 11000, "Moong Dal 1kg @ Rs.110/kg"),
                ("Toor Dal", 2.0, "kg", 10500, "Toor Dal 2kg @ Rs.105/kg"),
            ]
        },
        {
            "filename": "sample_en_005.jpg",
            "shop_name": "National Grocers",
            "invoice_number": "INV-2024-005",
            "date": "19/03/2024",
            "invoice_date": "2024-03-19",
            "items": [
                ("Groundnut Oil", 1.0, "L", 16500, "Groundnut Oil 1L @ Rs.165/L"),
                ("Coconut Oil", 1.0, "500ml", 9500, "Coconut Oil 500ml @ Rs.95/500ml"),
                ("Ghee", 1.0, "500g", 28000, "Ghee 500g @ Rs.280/500g"),
            ]
        },
    ]
    
    return generate_bills(bills_data, "en", "English")


def generate_hindi_bills():
    """Generate 5 Hindi bills with Devanagari text."""
    bills_data = [
        {
            "filename": "sample_hi_001.jpg",
            "shop_name": "पटेल किराना",
            "invoice_number": "INV-2024-006",
            "date": "15/03/2024",
            "invoice_date": "2024-03-15",
            "items": [
                ("चावल (बासमती)", 10.0, "kg", 4500, "चावल (बासमती) 10kg @ Rs.45/kg"),
                ("गेहूं का आटा", 5.0, "kg", 3000, "गेहूं का आटा 5kg @ Rs.30/kg"),
                ("सरसों का तेल", 2.0, "L", 12000, "सरसों का तेल 2L @ Rs.120/L"),
            ]
        },
        {
            "filename": "sample_hi_002.jpg",
            "shop_name": "शर्मा जनरल स्टोर",
            "invoice_number": "INV-2024-007",
            "date": "16/03/2024",
            "invoice_date": "2024-03-16",
            "items": [
                ("चीनी", 5.0, "kg", 4200, "चीनी 5kg @ Rs.42/kg"),
                ("नमक", 2.0, "kg", 1800, "नमक 2kg @ Rs.18/kg"),
                ("चाय पत्ती", 1.0, "500g", 9000, "चाय पत्ती 500g @ Rs.90/500g"),
            ]
        },
        {
            "filename": "sample_hi_003.jpg",
            "shop_name": "राम मेडिकल स्टोर",
            "invoice_number": "INV-2024-008",
            "date": "17/03/2024",
            "invoice_date": "2024-03-17",
            "items": [
                ("Paracetamol", 10.0, "pcs", 200, "Paracetamol 10pcs @ Rs.2/pc"),
                ("Bandage", 2.0, "pcs", 1500, "Bandage 2pcs @ Rs.15/pc"),
                ("Antiseptic", 1.0, "bottle", 4500, "Antiseptic 1 bottle @ Rs.45/bottle"),
            ]
        },
        {
            "filename": "sample_hi_004.jpg",
            "shop_name": "कृष्णा ट्रेडर्स",
            "invoice_number": "INV-2024-009",
            "date": "18/03/2024",
            "invoice_date": "2024-03-18",
            "items": [
                ("चना दाल", 2.0, "kg", 9500, "चना दाल 2kg @ Rs.95/kg"),
                ("मूंग दाल", 1.0, "kg", 11000, "मूंग दाल 1kg @ Rs.110/kg"),
                ("अरहर दाल", 2.0, "kg", 10500, "अरहर दाल 2kg @ Rs.105/kg"),
            ]
        },
        {
            "filename": "sample_hi_005.jpg",
            "shop_name": "भारत किराना",
            "invoice_number": "INV-2024-010",
            "date": "19/03/2024",
            "invoice_date": "2024-03-19",
            "items": [
                ("मूंगफली का तेल", 1.0, "L", 16500, "मूंगफली का तेल 1L @ Rs.165/L"),
                ("नारियल तेल", 1.0, "500ml", 9500, "नारियल तेल 500ml @ Rs.95/500ml"),
                ("घी", 1.0, "500g", 28000, "घी 500g @ Rs.280/500g"),
            ]
        },
    ]
    
    return generate_bills(bills_data, "hi", "Hindi")


def generate_marathi_bills():
    """Generate 5 Marathi bills with Devanagari text."""
    bills_data = [
        {
            "filename": "sample_mr_001.jpg",
            "shop_name": "देशमुख किराणा",
            "invoice_number": "INV-2024-011",
            "date": "15/03/2024",
            "invoice_date": "2024-03-15",
            "items": [
                ("तांदूळ (बासमती)", 10.0, "kg", 4500, "तांदूळ (बासमती) 10kg @ Rs.45/kg"),
                ("गव्हाचे पीठ", 5.0, "kg", 3000, "गव्हाचे पीठ 5kg @ Rs.30/kg"),
                ("मोहरीचे तेल", 2.0, "L", 12000, "मोहरीचे तेल 2L @ Rs.120/L"),
            ]
        },
        {
            "filename": "sample_mr_002.jpg",
            "shop_name": "जोशी जनरल स्टोअर",
            "invoice_number": "INV-2024-012",
            "date": "16/03/2024",
            "invoice_date": "2024-03-16",
            "items": [
                ("साखर", 5.0, "kg", 4200, "साखर 5kg @ Rs.42/kg"),
                ("मीठ", 2.0, "kg", 1800, "मीठ 2kg @ Rs.18/kg"),
                ("चहा पाने", 1.0, "500g", 9000, "चहा पाने 500g @ Rs.90/500g"),
            ]
        },
        {
            "filename": "sample_mr_003.jpg",
            "shop_name": "पाटील ट्रेडर्स",
            "invoice_number": "INV-2024-013",
            "date": "17/03/2024",
            "invoice_date": "2024-03-17",
            "items": [
                ("हरभरा डाळ", 2.0, "kg", 9500, "हरभरा डाळ 2kg @ Rs.95/kg"),
                ("मूग डाळ", 1.0, "kg", 11000, "मूग डाळ 1kg @ Rs.110/kg"),
                ("तूर डाळ", 2.0, "kg", 10500, "तूर डाळ 2kg @ Rs.105/kg"),
            ]
        },
        {
            "filename": "sample_mr_004.jpg",
            "shop_name": "महाराष्ट्र किराणा",
            "invoice_number": "INV-2024-014",
            "date": "18/03/2024",
            "invoice_date": "2024-03-18",
            "items": [
                ("शेंगदाणा तेल", 1.0, "L", 16500, "शेंगदाणा तेल 1L @ Rs.165/L"),
                ("खोबरेल तेल", 1.0, "500ml", 9500, "खोबरेल तेल 500ml @ Rs.95/500ml"),
                ("तूप", 1.0, "500g", 28000, "तूप 500g @ Rs.280/500g"),
            ]
        },
        {
            "filename": "sample_mr_005.jpg",
            "shop_name": "यादव स्टोअर",
            "invoice_number": "INV-2024-015",
            "date": "19/03/2024",
            "invoice_date": "2024-03-19",
            "items": [
                ("साबण", 4.0, "pcs", 3500, "साबण 4pcs @ Rs.35/pc"),
                ("वॉशिंग पावडर", 1.0, "kg", 8500, "वॉशिंग पावडर 1kg @ Rs.85/kg"),
                ("टूथपेस्ट", 2.0, "pcs", 5500, "टूथपेस्ट 2pcs @ Rs.55/pc"),
            ]
        },
    ]
    
    return generate_bills(bills_data, "mr", "Marathi")


def generate_bills(bills_data, lang_code, lang_name):
    """Generate bill images and return ground truth data."""
    base_path = os.path.join(os.path.dirname(__file__), "sample_data", "bills", lang_code)
    os.makedirs(base_path, exist_ok=True)
    
    ground_truth_bills = []
    font = ImageFont.load_default()
    
    for bill_data in bills_data:
        # Create image
        img = Image.new('RGB', (WIDTH, HEIGHT), BG_COLOR)
        draw = ImageDraw.Draw(img)
        
        # Build text lines for the bill
        lines = []
        lines.append(f"{bill_data['shop_name']}")
        lines.append("")
        lines.append(f"GSTIN: {GSTIN}")
        lines.append(f"Invoice: {bill_data['invoice_number']}")
        lines.append(f"Date: {bill_data['date']}")
        lines.append("123 Market Street, Pune - 411001")
        lines.append("Phone: 00000-00000")
        lines.append("")
        lines.append("-" * 60)
        lines.append("Description            Qty  Unit   Rate      Amount")
        lines.append("-" * 60)
        
        # Calculate amounts and add item lines
        line_items = []
        item_amounts = []
        for desc, qty, unit, rate_paise, display_line in bill_data['items']:
            amount_paise = round(qty * rate_paise)
            item_amounts.append((qty, rate_paise))
            
            # Format line for display (abbreviated to fit)
            rate_display = format_rupees(rate_paise)
            amount_display = format_rupees(amount_paise)
            lines.append(f"{desc[:20]:<20} {qty:>4} {unit:<4} {rate_display:>9} {amount_display:>9}")
            
            # Store ground truth
            line_items.append({
                "description": desc,
                "quantity": qty,
                "unit": unit,
                "rate_paise": rate_paise,
                "amount_paise": amount_paise
            })
        
        # Calculate totals
        subtotal_paise, cgst_paise, sgst_paise, total_paise = calculate_totals(item_amounts)
        
        lines.append("-" * 60)
        lines.append(f"{'Subtotal':<50} {format_rupees(subtotal_paise):>9}")
        lines.append(f"{'CGST (5%)':<50} {format_rupees(cgst_paise):>9}")
        lines.append(f"{'SGST (5%)':<50} {format_rupees(sgst_paise):>9}")
        lines.append("-" * 60)
        lines.append(f"{'TOTAL':<50} {format_rupees(total_paise):>9}")
        lines.append("")
        lines.append("Thank you for your business")
        
        # Draw all lines
        draw_bill_lines(draw, font, lines)
        
        # Save image
        image_path = os.path.join(base_path, bill_data['filename'])
        save_bill(img, image_path)
        
        # Store ground truth
        ground_truth_bills.append({
            "filename": bill_data['filename'],
            "language": lang_code,
            "ground_truth": {
                "shop_name": bill_data['shop_name'],
                "gstin": GSTIN,
                "invoice_number": bill_data['invoice_number'],
                "invoice_date": bill_data['invoice_date'],
                "subtotal_paise": subtotal_paise,
                "cgst_paise": cgst_paise,
                "sgst_paise": sgst_paise,
                "igst_paise": 0,
                "total_paise": total_paise,
                "line_items": line_items
            }
        })
    
    print(f"Generated {len(bills_data)} {lang_name} bills in {base_path}")
    return ground_truth_bills


def main():
    """Generate all bills and labels.json."""
    print("Generating synthetic bill images...")
    print("=" * 70)
    
    # Generate bills for all languages
    all_bills = []
    all_bills.extend(generate_english_bills())
    all_bills.extend(generate_hindi_bills())
    all_bills.extend(generate_marathi_bills())
    
    # Create labels.json
    labels_data = {
        "version": "1.0",
        "generated_by": "generate_bills.py",
        "note": "All money values in integer paise (1 rupee = 100 paise). No real personal data.",
        "bills": all_bills
    }
    
    labels_path = os.path.join(os.path.dirname(__file__), "sample_data", "labels.json")
    with open(labels_path, 'w', encoding='utf-8') as f:
        json.dump(labels_data, f, indent=2, ensure_ascii=False)
    
    print("=" * 70)
    print(f"✓ Generated {len(all_bills)} bill images")
    print(f"✓ Created ground truth file: {labels_path}")
    print("\nSummary:")
    print(f"  - English bills: 5")
    print(f"  - Hindi bills: 5")
    print(f"  - Marathi bills: 5")
    print(f"  - Total: {len(all_bills)} bills")


if __name__ == "__main__":
    main()

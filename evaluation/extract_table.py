import json

with open(r'c:\Users\asus\OneDrive\Desktop\inovice\evaluation\results\ocr_test_results.json', encoding='utf-8') as f:
    data = json.load(f)

print("filename | lang | success | time(s) | avg_conf | lines | gstin | inv_num | date | total")
for bill in data['bills']:
    fc = bill['field_checks']
    print("{} | {} | {} | {} | {} | {} | {} | {} | {} | {}".format(
        bill['filename'],
        bill['language'],
        'Y' if bill['success'] else 'N',
        bill['processing_time_sec'],
        bill['avg_confidence'],
        bill['line_count'],
        'Y' if fc.get('gstin') else 'N',
        'Y' if fc.get('invoice_number') else 'N',
        'Y' if fc.get('date') else 'N',
        'Y' if fc.get('total') else 'N',
    ))

# Installed versions
import subprocess, sys
result = subprocess.run([sys.executable, '-m', 'pip', 'show', 'paddlepaddle', 'paddleocr', 'numpy', 'opencv-python', 'Pillow'], 
    capture_output=True, text=True)
for line in result.stdout.splitlines():
    if line.startswith('Name:') or line.startswith('Version:'):
        print(line)

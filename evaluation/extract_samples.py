import json

with open(r'c:\Users\asus\OneDrive\Desktop\inovice\evaluation\results\ocr_test_results.json', encoding='utf-8') as f:
    data = json.load(f)

for bill in data['bills']:
    if bill['filename'] in ['sample_en_001.jpg', 'sample_hi_001.jpg', 'sample_mr_001.jpg']:
        print("=== {} (lang={}, conf={}, time={}s, lines={}) ===".format(
            bill['filename'], bill['language'], bill['avg_confidence'],
            bill['processing_time_sec'], bill['line_count']))
        lines = bill['raw_text_joined'].split('\n')
        for i, line in enumerate(lines[:12], 1):
            print("  {}: {}".format(i, line))
        print()
        lc = bill['low_confidence_lines']
        if lc:
            print("  Low confidence lines:")
            for item in lc:
                print("    [{}] {}".format(item['confidence'], item['text']))
        else:
            print("  No low-confidence lines (all >= 0.60)")
        print()

print("=== ALL LOW CONFIDENCE LINES (confidence < 0.60) ===")
found_any = False
for bill in data['bills']:
    for lc in bill['low_confidence_lines']:
        print("  {} [{}]: {}".format(bill['filename'], lc['confidence'], lc['text']))
        found_any = True
if not found_any:
    print("  None — all lines scored >= 0.60")

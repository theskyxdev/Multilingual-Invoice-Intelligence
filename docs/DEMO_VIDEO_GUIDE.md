# 🎬 Demo Video/GIF Creation Guide

This guide will help you create a professional demo video or GIF showing the complete workflow of the **Multilingual Invoice Intelligence** application.

---

## 🎯 Goal

Create a 2-3 minute demo video showing:
1. Upload an invoice
2. Watch OCR processing
3. View extracted fields
4. Make a correction
5. View monthly summary

---

## 🛠️ Tools (Choose One)

### Option 1: Screen Recording → GIF (Recommended)

**ScreenToGif** (Windows, Free)
- Download: https://www.screentogif.com/
- Records screen directly to GIF
- Built-in editor (crop, resize, add text)
- Output: Optimized GIF (< 10MB)

**Steps:**
1. Download & install ScreenToGif
2. Open the app → Click "Recorder"
3. Resize the recording frame to your browser window
4. Click "Record" → Perform the workflow (see script below)
5. Click "Stop" → Opens editor
6. Remove unnecessary frames, add text annotations
7. File → Save As → Optimize GIF
8. Upload to GitHub repo (create `demo/` folder)

### Option 2: Screen Recording → MP4 Video

**OBS Studio** (Windows/Mac/Linux, Free)
- Download: https://obsproject.com/
- Professional-grade recording
- Output: MP4 video
- Can upload to YouTube/Loom

**Steps:**
1. Install OBS Studio
2. Add source → Display Capture (or Window Capture)
3. Settings → Output → Recording Quality: "High Quality, Medium File Size"
4. Click "Start Recording"
5. Perform the workflow
6. Click "Stop Recording"
7. Find video in Videos folder
8. Upload to YouTube as unlisted video
9. Add link to README.md

### Option 3: Browser Extension (Easiest)

**Loom** (Chrome Extension, Free)
- Install: https://chrome.google.com/webstore (search "Loom")
- Records browser tab only
- Auto-uploads to Loom.com
- Get shareable link

**Steps:**
1. Install Loom extension
2. Click Loom icon → "Start Recording"
3. Choose "Current Tab"
4. Perform the workflow
5. Click "Stop" → Auto-uploads
6. Copy share link → Add to README

---

## 📝 Demo Script (Follow This)

### Preparation (Before Recording)

1. **Clear browser history** (fresh state)
2. **Close unnecessary tabs** (reduce clutter)
3. **Set browser zoom to 100%**
4. **Have a sample invoice ready** (from `evaluation/sample_data/bills/en/sample_en_001.jpg`)
5. **Start both servers:**
   ```bash
   # Terminal 1: Backend
   .venv\Scripts\Activate.ps1
   uvicorn backend.app.main:app --port 8000 --reload
   
   # Terminal 2: Frontend
   cd frontend
   npm run dev
   ```
6. **Open http://localhost:5173** in browser
7. **Prepare your mouse movements** (practice once without recording)

---

### Recording Script (2-3 minutes)

#### 🎬 Scene 1: Intro (5 seconds)
- Show homepage with sidebar navigation
- Hover over "Upload" in sidebar
- **[Optional: Add text overlay: "Multilingual Invoice Intelligence"]**

#### 🎬 Scene 2: Upload Invoice (20 seconds)
1. Click "Upload" in sidebar
2. Show the drag-drop zone
3. **Click "Select File"** (or drag invoice into zone)
4. Select `sample_en_001.jpg` from your computer
5. Watch the **3-step progress animation**:
   - ✅ Uploading...
   - ✅ Running OCR...
   - ✅ Extracting fields...
6. Wait for success message
7. Click **"View Details"** button

#### 🎬 Scene 3: Review Extracted Data (30 seconds)
1. Show the **bill detail page**
2. **Left side**: Original invoice image (zoom in slightly)
3. **Right side**: Extracted fields
4. **Point out key fields** (move mouse slowly over each):
   - Shop name: "ABC Traders"
   - GSTIN: "29ABCDE1234F1Z5"
   - Invoice number: "INV-2024-001"
   - Date: "29 Dec 2026"
   - Subtotal: ₹1,000.00
   - CGST: ₹90.00
   - SGST: ₹90.00
   - Total: ₹1,180.00
5. Scroll down to see **line items table**

#### 🎬 Scene 4: Make a Correction (20 seconds)
1. **Click on the "Shop Name" field** (shows edit mode)
2. Change "ABC Traders" → "ABC Super Traders"
3. Click outside to save (or press Enter)
4. **Show success notification**: "Correction saved"
5. **[Optional: Add text overlay: "All corrections are logged for accuracy tracking"]**

#### 🎬 Scene 5: View Summary Page (30 seconds)
1. Click **"Summary"** in sidebar
2. Show **KPI cards** at top:
   - Total Bills: 1
   - Total Amount: ₹1,180.00
   - Total CGST: ₹90.00
   - Total SGST: ₹90.00
   - Avg Bill Value: ₹1,180.00
3. Scroll down to **monthly table**
4. Show **December 2026** row with 1 bill
5. Click the month row → **bills table filters automatically**
6. Show the invoice in the filtered table

#### 🎬 Scene 6: Search & Filter (15 seconds)
1. Use **search box**: Type "ABC"
2. Show filtered results
3. Clear search
4. **[Optional: Click "Download CSV" button]**

#### 🎬 Scene 7: Outro (5 seconds)
- Navigate back to "Bills" page
- Show all uploaded bills in list view
- **[Add text overlay: "GitHub: theskyxdev/Multilingual-Invoice-Intelligence"]**
- Fade out or end recording

---

## 🎨 Post-Production Tips

### For GIFs (ScreenToGif)

1. **Delete unnecessary frames:**
   - Long pauses (> 2 seconds)
   - Mistakes or hesitations
   - Loading spinners (keep only 1-2 rotations)

2. **Add text annotations:**
   - Click "Captions" → Add text overlay
   - Annotate key features: "OCR with PaddleOCR", "Fuzzy GSTIN matching", etc.

3. **Optimize file size:**
   - File → Options → Encoder → Set to "FFmpeg"
   - Quality: 90%
   - Frame rate: Reduce to 15 fps (from 30 fps)
   - Target size: < 10MB for GitHub

4. **Preview before saving:**
   - Play the GIF to ensure smooth playback
   - Check that all text is readable

### For Videos (OBS/Loom)

1. **Trim start/end:**
   - Remove awkward starts (fumbling, clicking record)
   - Remove long endings (closing browser, stopping recording)

2. **Add intro/outro (optional):**
   - Use free tools like **Kapwing** or **Canva**
   - 3-second title card: "Multilingual Invoice Intelligence Demo"
   - 2-second outro: GitHub logo + repo link

3. **Add captions (optional):**
   - YouTube auto-generates captions
   - Edit for accuracy in YouTube Studio

4. **Set video quality:**
   - 1080p (1920x1080) preferred
   - 720p (1280x720) acceptable
   - Compress if > 50MB (use HandBrake)

---

## 📤 Publishing the Demo

### Option A: GitHub README Embed (GIF)

1. Create `demo/` folder in repo:
   ```bash
   mkdir demo
   ```

2. Copy your GIF to `demo/workflow.gif`

3. Commit and push:
   ```bash
   git add demo/workflow.gif
   git commit -m "docs: add demo GIF showing full workflow"
   git push origin main
   ```

4. Add to README.md:
   ```markdown
   ## 🎥 Demo
   
   ![Demo Workflow](demo/workflow.gif)
   
   **Watch the full workflow:** Upload → OCR → Extract → Correct → Summary
   ```

### Option B: YouTube Video Link

1. Upload to YouTube (set as "Unlisted")
2. Add to README.md:
   ```markdown
   ## 🎥 Demo Video
   
   [![Watch Demo](https://img.youtube.com/vi/YOUR_VIDEO_ID/0.jpg)](https://www.youtube.com/watch?v=YOUR_VIDEO_ID)
   
   **[▶️ Watch full demo (2 min)](https://youtu.be/YOUR_VIDEO_ID)**
   ```

### Option C: Loom Embed

1. Get share link from Loom
2. Add to README.md:
   ```markdown
   ## 🎥 Demo
   
   **[▶️ Watch full demo (2 min)](https://www.loom.com/share/your-video-id)**
   ```

---

## ✅ Checklist Before Recording

- [ ] Backend server running (http://localhost:8000)
- [ ] Frontend server running (http://localhost:5173)
- [ ] Sample invoice ready (`evaluation/sample_data/bills/en/sample_en_001.jpg`)
- [ ] Browser zoom at 100%
- [ ] Close unnecessary tabs/windows
- [ ] Practice workflow once (without recording)
- [ ] Recording tool installed and tested
- [ ] Know where "Stop Recording" button is

---

## 🎓 For Your Viva

**Show this demo during your presentation:**
- Play the video/GIF while you explain each step
- Highlight key features: OCR accuracy, fuzzy GSTIN, corrections tracking
- Mention: "This is a live demo, not a mockup"

**Backup plan:**
- If video doesn't play, do a **live demo** instead
- Have the servers running before presentation
- Keep the sample invoice ready

---

## 🔗 Resources

- **ScreenToGif**: https://www.screentogif.com/
- **OBS Studio**: https://obsproject.com/
- **Loom**: https://www.loom.com/
- **Kapwing** (video editing): https://www.kapwing.com/
- **HandBrake** (video compression): https://handbrake.fr/

---

## 💡 Pro Tips

1. **Keep it fast-paced**: Don't linger on any screen > 10 seconds
2. **Show, don't tell**: Let the UI speak for itself
3. **Use smooth mouse movements**: No erratic clicking
4. **Test on mobile** (if recording mobile app demo)
5. **Record in HD**: 1080p minimum for clarity
6. **Add background music** (optional): Use royalty-free music from YouTube Audio Library

---

**Ready to record? Follow the script above and you'll have a professional demo in 10 minutes!** 🎬

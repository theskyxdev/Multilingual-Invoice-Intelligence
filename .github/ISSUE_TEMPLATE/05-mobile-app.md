---
name: 📱 Mobile App (React Native)
about: Build native iOS/Android app with camera capture
title: "Build React Native mobile app with camera integration"
labels: enhancement, mobile, priority-medium
assignees: ''
---

## 📋 Description

Build a native mobile app (iOS + Android) using React Native to enable shop owners to capture and process invoices directly from their phone camera.

## 🔍 Why Mobile App?

**User Pain Points:**
- Opening browser on phone is slow
- Web app doesn't access native camera easily
- Want offline invoice capture (process when back online)
- Push notifications for processing complete

**Mobile Benefits:**
- **Camera integration**: Instant capture with auto-focus, flash control
- **Offline mode**: Capture photos, upload when connected
- **Push notifications**: "Invoice processed successfully"
- **Gallery access**: Import existing photos from phone
- **Faster UX**: Native performance, no browser overhead

## 💡 Proposed Solution

### Tech Stack

- **React Native** - Share code with web app (70%+ reuse)
- **Expo** - Simplified build & deployment
- **react-native-vision-camera** - High-quality camera access
- **react-native-image-crop-picker** - Gallery import & cropping
- **react-native-push-notification** - Local & remote notifications
- **AsyncStorage** - Offline queue storage

### Features (MVP)

1. **Camera Capture**
   - Live preview with auto-focus
   - Flash control (on/off/auto)
   - Document detection (edge detection)
   - Auto-crop to invoice boundaries
   - Multi-shot (capture 5 invoices in a row)

2. **Offline Queue**
   - Capture photos when no internet
   - Store in local queue with thumbnails
   - Auto-upload when connection restored
   - Show sync status

3. **Invoice Review**
   - View captured photos before upload
   - Delete/retake if blurry
   - Swipe to review multiple

4. **Processing Workflow**
   - Upload to backend API
   - Show progress (uploading → OCR → extracting)
   - Push notification when complete
   - View extracted fields

5. **History**
   - List of processed invoices
   - Search by shop name, date
   - Tap to view details
   - Monthly summary stats

## 🛠️ Implementation Steps

### Phase 1: Setup (1 week)

```bash
# Install Expo CLI
npm install -g expo-cli

# Create new app
expo init invoice-app --template blank-typescript

# Install dependencies
npm install @react-navigation/native @react-navigation/stack
npm install react-native-vision-camera react-native-image-crop-picker
npm install @react-native-async-storage/async-storage
npm install axios react-query
```

### Phase 2: Camera Screen (1 week)

- Implement camera preview
- Document edge detection (OpenCV.js or ML Kit)
- Capture button with animation
- Auto-crop captured image
- Save to local storage

### Phase 3: Offline Queue (3 days)

- AsyncStorage for pending uploads
- Background sync service
- Network status monitoring
- Retry logic for failed uploads

### Phase 4: API Integration (3 days)

- Reuse existing backend API (`/bills/upload`, `/bills/{id}/ocr`)
- Add authentication (JWT tokens)
- Handle multipart/form-data uploads
- Real-time progress updates

### Phase 5: UI Screens (1 week)

- Home screen (recent invoices)
- Camera screen
- Review screen (before upload)
- Detail screen (extracted fields)
- Settings screen (language, notifications)

### Phase 6: Push Notifications (2 days)

- Set up Firebase Cloud Messaging (FCM)
- Backend sends notification when processing complete
- Local notifications for offline queue reminders

### Phase 7: Testing & Polish (1 week)

- Test on iOS & Android devices
- Handle edge cases (low storage, slow network)
- Performance optimization
- App store screenshots & descriptions

## 📱 Screen Flow

```
┌──────────────────┐
│   Home Screen    │
│  Recent invoices │
│  [+ Camera]      │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Camera Screen   │
│  Live preview    │
│  [Capture] 📸    │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Review Screen   │
│  Thumbnail       │
│ [Retake][Upload] │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Processing...    │
│  ⏳ Uploading    │
│  ⏳ OCR          │
│  ⏳ Extracting   │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Detail Screen   │
│  Shop: ABC       │
│  Total: ₹1234.56 │
│ [Edit][Share]    │
└──────────────────┘
```

## 📚 Tech Stack

| Library | Purpose |
|---------|---------|
| React Native | Cross-platform framework |
| Expo | Build tooling & managed workflow |
| react-native-vision-camera | High-performance camera |
| react-native-image-crop-picker | Gallery import |
| react-navigation | Navigation |
| AsyncStorage | Local storage |
| react-query | API state management |
| Firebase Cloud Messaging | Push notifications |

## 📊 Success Metrics

- App size < 50MB (compressed)
- Camera capture < 500ms
- Upload success rate > 95%
- Support iOS 13+ and Android 8+
- 4.5+ star rating on stores

## ⏱️ Effort Estimate

**Total: 6 weeks**
- Setup & infrastructure: 1 week
- Camera & image capture: 1 week
- Offline queue: 3 days
- API integration: 3 days
- UI/UX screens: 1 week
- Push notifications: 2 days
- Testing & polish: 1 week
- App store submission: 1 week

## 🚀 Deployment

**iOS:**
- Apple Developer account ($99/year)
- TestFlight for beta testing
- App Store submission

**Android:**
- Google Play Console ($25 one-time)
- Internal testing track
- Production release

## 🔗 Related Issues

- #6 (Authentication - needed for mobile login)
- #2 (Batch upload - capture multiple invoices)
- #3 (Email integration - alternative to app)

## 📋 Checklist

- [ ] Set up Expo project
- [ ] Implement camera screen
- [ ] Add document edge detection
- [ ] Build offline queue
- [ ] Integrate backend API
- [ ] Add authentication (JWT)
- [ ] Design all UI screens
- [ ] Set up push notifications (FCM)
- [ ] Test on real devices (iOS + Android)
- [ ] Optimize performance & bundle size
- [ ] Create app store assets (icons, screenshots)
- [ ] Submit to App Store & Play Store

---
name: 🤖 ML-Based Extraction Model
about: Replace rule-based extraction with LayoutLM/Donut
title: "Replace rule-based extraction with ML model (LayoutLM/Donut)"
labels: enhancement, ml, priority-high
assignees: ''
---

## 📋 Description

Replace the current rule-based field extraction with a machine learning model for better accuracy and robustness across diverse invoice layouts.

## 🔍 Current Implementation

- Uses regex patterns and fuzzy matching in `backend/app/services/extraction.py`
- Works well for structured invoices but struggles with varied layouts
- Requires manual rule updates for new invoice patterns
- Accuracy: ~85% on standard formats

## 💡 Proposed Solution

Implement a document understanding model:

**Option 1: LayoutLM v3**
- Pre-trained on document layouts
- Fine-tune on annotated invoice dataset
- Supports text + layout + image features

**Option 2: Donut**
- End-to-end OCR-free document understanding
- No need for separate OCR step
- Better for varied layouts

## ✅ Benefits

- **Higher accuracy**: Target 95%+ field extraction rate
- **Layout flexibility**: Handle non-standard invoice formats
- **Self-improvement**: Learn from user corrections over time
- **Multilingual**: Better support for mixed-language invoices

## 🛠️ Implementation Steps

1. **Data Collection** (1 week)
   - Collect 500+ annotated invoices (EN/HI/MR)
   - Use existing database corrections as training signal
   - Create train/val/test splits (70/15/15)

2. **Model Setup** (1 week)
   - Install Hugging Face Transformers
   - Load pre-trained LayoutLM-v3-base
   - Set up training pipeline with PyTorch

3. **Training** (2 weeks)
   - Fine-tune on annotated dataset
   - Hyperparameter tuning
   - Evaluate on test set (target: F1 > 0.95)

4. **Integration** (1 week)
   - Create `MLExtractor` class implementing `BaseExtractor`
   - Add model switching config flag
   - A/B test against rule-based extractor

5. **Deployment** (1 week)
   - Optimize inference speed (ONNX conversion)
   - Set up model versioning
   - Monitor accuracy in production

## 📚 Resources

- [LayoutLM Paper](https://arxiv.org/abs/1912.13318)
- [LayoutLM v3](https://arxiv.org/abs/2204.08387)
- [Donut Paper](https://arxiv.org/abs/2111.15664)
- [Hugging Face Tutorial](https://huggingface.co/docs/transformers/model_doc/layoutlmv3)

## 📊 Success Metrics

- Field extraction accuracy > 95%
- Inference time < 2 seconds per invoice
- Support 10+ new invoice formats without code changes
- User correction rate < 5%

## ⏱️ Effort Estimate

**Total: 6 weeks**
- Data collection & annotation: 1 week
- Model research & setup: 1 week
- Training & evaluation: 2 weeks
- Integration & testing: 1 week
- Deployment & monitoring: 1 week

## 🔗 Related Issues

- #2 (Batch processing - requires fast inference)
- #5 (Mobile app - needs lightweight model)

"""
Tests for upload endpoint and image processing.

Tests file validation, upload, processing, preview, and download.
"""
import io
import pytest

from httpx import AsyncClient


class TestFileValidation:
    """Tests for file type and size validation."""
    
    @pytest.mark.anyio
    async def test_reject_unsupported_type(self, client: AsyncClient):
        """Upload a .txt file should return 400."""
        file_content = b"This is not an image"
        files = {"file": ("test.txt", io.BytesIO(file_content), "text/plain")}
        
        response = await client.post("/bills/upload", files=files)
        
        assert response.status_code == 400
        assert "Unsupported file type" in response.json()["detail"]
    
    @pytest.mark.anyio
    async def test_reject_oversized_file(self, client: AsyncClient):
        """Upload a file larger than 10MB should return 400."""
        # Create 11 MB of data (slightly over limit)
        file_content = b"x" * (11 * 1024 * 1024)
        files = {"file": ("large.jpg", io.BytesIO(file_content), "image/jpeg")}
        
        response = await client.post("/bills/upload", files=files)
        
        assert response.status_code == 400
        assert "File too large" in response.json()["detail"]


class TestUpload:
    """Tests for successful uploads."""
    
    @pytest.mark.anyio
    async def test_upload_jpeg_creates_bill(self, client: AsyncClient, test_invoice_jpg: str):
        """Upload a JPEG should create a bill with status='uploaded'."""
        with open(test_invoice_jpg, "rb") as f:
            files = {"file": ("test_invoice.jpg", f, "image/jpeg")}
            
            response = await client.post("/bills/upload", files=files)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "bill_id" in data
        assert data["status"] == "uploaded"
        assert "upload_timestamp" in data
    
    @pytest.mark.anyio
    async def test_upload_jpeg_processed_path(self, client: AsyncClient, test_invoice_jpg: str):
        """Upload a JPEG should result in processed_image_path being set."""
        with open(test_invoice_jpg, "rb") as f:
            files = {"file": ("test_invoice.jpg", f, "image/jpeg")}
            
            response = await client.post("/bills/upload", files=files)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["processed_image_path"] is not None
    
    @pytest.mark.anyio
    async def test_upload_png_processed_path(self, client: AsyncClient, test_invoice_png: str):
        """Upload a PNG should result in processed_image_path being set."""
        with open(test_invoice_png, "rb") as f:
            files = {"file": ("test_invoice.png", f, "image/png")}
            
            response = await client.post("/bills/upload", files=files)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["processed_image_path"] is not None
    
    @pytest.mark.anyio
    async def test_upload_pdf_no_processing(self, client: AsyncClient, test_pdf_bytes: bytes):
        """Upload a PDF should NOT have processed_image_path."""
        files = {"file": ("test.pdf", io.BytesIO(test_pdf_bytes), "application/pdf")}
        
        response = await client.post("/bills/upload", files=files)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["processed_image_path"] is None
    
    @pytest.mark.anyio
    async def test_upload_duplicate_warning(self, client: AsyncClient, test_invoice_jpg: str):
        """Uploading the same file twice should show duplicate_warning."""
        file_content = open(test_invoice_jpg, "rb").read()
        
        # First upload
        files1 = {"file": ("test.jpg", io.BytesIO(file_content), "image/jpeg")}
        response1 = await client.post("/bills/upload", files=files1)
        bill1_id = response1.json()["bill_id"]
        
        # Second upload (same content)
        files2 = {"file": ("test2.jpg", io.BytesIO(file_content), "image/jpeg")}
        response2 = await client.post("/bills/upload", files=files2)
        
        assert response2.status_code == 200
        data = response2.json()
        
        assert data["duplicate_warning"] is True
        assert data["existing_bill_id"] == bill1_id


class TestPreview:
    """Tests for preview endpoint."""
    
    @pytest.mark.anyio
    async def test_preview_returns_image(self, client: AsyncClient, test_invoice_jpg: str):
        """GET /bills/{id}/preview should return the processed image."""
        # Upload first
        with open(test_invoice_jpg, "rb") as f:
            files = {"file": ("test.jpg", f, "image/jpeg")}
            upload_response = await client.post("/bills/upload", files=files)
        
        bill_id = upload_response.json()["bill_id"]
        
        # Get preview
        response = await client.get(f"/bills/{bill_id}/preview")
        
        assert response.status_code == 200
        assert "image/jpeg" in response.headers.get("content-type", "")
    
    @pytest.mark.anyio
    async def test_preview_not_found(self, client: AsyncClient):
        """GET /bills/9999/preview should return 404."""
        response = await client.get("/bills/9999/preview")
        
        assert response.status_code == 404
    
    @pytest.mark.anyio
    async def test_preview_original_for_pdf(self, client: AsyncClient, test_pdf_bytes: bytes):
        """PDF preview should return the original PDF."""
        # Upload PDF
        files = {"file": ("test.pdf", io.BytesIO(test_pdf_bytes), "application/pdf")}
        upload_response = await client.post("/bills/upload", files=files)
        
        bill_id = upload_response.json()["bill_id"]
        
        # Get preview - should fail because no processed image for PDF
        response = await client.get(f"/bills/{bill_id}/preview")
        
        # PDF has no preview (no processed image)
        assert response.status_code == 404


class TestDownload:
    """Tests for download endpoint."""
    
    @pytest.mark.anyio
    async def test_download_returns_file(self, client: AsyncClient, test_invoice_jpg: str):
        """GET /bills/{id}/download should return the original file."""
        # Upload first
        with open(test_invoice_jpg, "rb") as f:
            files = {"file": ("test.jpg", f, "image/jpeg")}
            upload_response = await client.post("/bills/upload", files=files)
        
        bill_id = upload_response.json()["bill_id"]
        
        # Download
        response = await client.get(f"/bills/{bill_id}/download")
        
        assert response.status_code == 200
        assert "content-disposition" in response.headers
    
    @pytest.mark.anyio
    async def test_download_not_found(self, client: AsyncClient):
        """GET /bills/9999/download should return 404."""
        response = await client.get("/bills/9999/download")
        
        assert response.status_code == 404
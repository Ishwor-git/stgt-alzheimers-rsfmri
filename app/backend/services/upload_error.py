"""Raised when an uploaded file fails validation; routers turn it into an HTTP error."""


class UploadError(ValueError):
    def __init__(self, message, status_code=422):
        super().__init__(message)
        self.status_code = status_code   # 413 for size limits, 422 for content

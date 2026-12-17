import uuid
from datetime import datetime
from rest_framework.response import Response


class ApiResponse:
    @staticmethod
    def success(
        *,
        message: str,
        data=None,
        status_code=200
    ):
        return Response(
            {
                "success": True,
                "message": message,
                "data": data if data is not None else {},
                "meta": ApiResponse._meta()
            },
            status=status_code
        )

    @staticmethod
    def error(
        *,
        message: str,
        code: str = "UNKNOWN_ERROR",
        details=None,
        status_code=400
    ):
        return Response(
            {
                "success": False,
                "message": message,
                "error": {
                    "code": code,
                    "details": details or {}
                },
                "meta": ApiResponse._meta()
            },
            status=status_code
        )

    @staticmethod
    def _meta():
        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "request_id": uuid.uuid4().hex[:8]
        }

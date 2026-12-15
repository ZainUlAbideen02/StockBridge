from fastapi import HTTPException, status


class StockBridgeHTTPException(HTTPException):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(status_code=status_code, detail=detail)


def unauthorized(
    detail: str = "Invalid or missing authentication credentials",
) -> StockBridgeHTTPException:
    return StockBridgeHTTPException(status.HTTP_401_UNAUTHORIZED, detail)


def forbidden(
    detail: str = "You do not have permission to perform this action",
) -> StockBridgeHTTPException:
    return StockBridgeHTTPException(status.HTTP_403_FORBIDDEN, detail)


def not_found(resource: str = "Resource") -> StockBridgeHTTPException:
    return StockBridgeHTTPException(status.HTTP_404_NOT_FOUND, f"{resource} not found")

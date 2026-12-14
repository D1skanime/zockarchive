"""Order lifecycle ownership is retained by the transfer handler facade.

The public database handler remains the dependency-injection boundary so order
claims and legacy transfer sessions use the same transaction policy.
"""

from .download_transfer_session_handler import DBDownloadTransfersHandler

__all__ = ["DBDownloadTransfersHandler"]

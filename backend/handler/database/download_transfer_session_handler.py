"""Compose download-order and transfer-session persistence responsibilities."""

from .base_handler import DBBaseHandler
from .download_order_handler import DownloadOrderHandlerMixin
from .download_transfer_session_observation import (
    DownloadTransferSessionObservationMixin,
)


class DBDownloadTransfersHandler(
    DownloadOrderHandlerMixin,
    DownloadTransferSessionObservationMixin,
    DBBaseHandler,
):
    pass

import type {
  DownloadOrderAttemptResponse,
  DownloadOrderResponse,
} from "@/__generated__";
import api from "@/services/api";

const ORDERS_PATH = "/download-transfer-sessions/orders";

export function getDownloadOrders(): Promise<DownloadOrderResponse[]> {
  return api.get<DownloadOrderResponse[]>(ORDERS_PATH).then(({ data }) => data);
}

export function getDownloadOrder(id: string): Promise<DownloadOrderResponse> {
  return api
    .get<DownloadOrderResponse>(`${ORDERS_PATH}/${id}`)
    .then(({ data }) => data);
}

export function claimDownloadOrderEntry(
  orderId: string,
  entryId: string,
): Promise<DownloadOrderAttemptResponse> {
  return api
    .post<DownloadOrderAttemptResponse>(
      `${ORDERS_PATH}/${orderId}/entries/${entryId}/claim`,
    )
    .then(({ data }) => data);
}

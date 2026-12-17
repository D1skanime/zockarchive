import type {
  DownloadOrderCreateRequest,
  DownloadOrderAttemptResponse,
  DownloadOrderFinishRequest,
  DownloadOrderObservationRequest,
  DownloadOrderResponse,
} from "@/__generated__";
import api from "@/services/api";

const ORDERS_PATH = "/download-transfer-sessions/orders";

export function getDownloadOrders(): Promise<DownloadOrderResponse[]> {
  return api.get<DownloadOrderResponse[]>(ORDERS_PATH).then(({ data }) => data);
}

export function clearDownloadOrderHistory(romId?: number): Promise<void> {
  return api
    .delete<void>(ORDERS_PATH, {
      params: romId === undefined ? undefined : { rom_id: romId },
    })
    .then(() => undefined);
}

export function dismissDownloadOrderEntry(
  orderId: string,
  entryId: string,
): Promise<void> {
  return api
    .delete<void>(`${ORDERS_PATH}/${orderId}/entries/${entryId}`)
    .then(() => undefined);
}

export function createDownloadOrder(
  payload: DownloadOrderCreateRequest,
): Promise<DownloadOrderResponse> {
  return api
    .post<DownloadOrderResponse>(ORDERS_PATH, payload)
    .then(({ data }) => data);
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

export function observeDownloadOrderAttempt(
  orderId: string,
  entryId: string,
  attemptId: string,
  payload: DownloadOrderObservationRequest,
): Promise<DownloadOrderAttemptResponse> {
  return api
    .post<DownloadOrderAttemptResponse>(
      `${ORDERS_PATH}/${orderId}/entries/${entryId}/attempts/${attemptId}/observe`,
      payload,
    )
    .then(({ data }) => data);
}

export function finishDownloadOrderAttempt(
  orderId: string,
  entryId: string,
  attemptId: string,
  payload: DownloadOrderFinishRequest,
): Promise<DownloadOrderResponse> {
  return api
    .post<DownloadOrderResponse>(
      `${ORDERS_PATH}/${orderId}/entries/${entryId}/attempts/${attemptId}/finish`,
      payload,
    )
    .then(({ data }) => data);
}

import { ref } from "vue";
import type { SnackbarOptions } from "@/v2/composables/useSnackbar";

type Translate = (key: string, values?: Record<string, string>) => string;

type ErrorSnackbar = {
  error: (message: string, options?: SnackbarOptions) => void;
};

export function useMatchRomFeedback(
  translate: Translate,
  snackbar: ErrorSnackbar,
) {
  const matchError = ref<string | null>(null);

  function resetMatchFeedback() {
    matchError.value = null;
  }

  function showUpdateError() {
    matchError.value = translate("rom.update-failed");
    snackbar.error(matchError.value, { icon: "mdi-close-circle" });
  }

  function showMediaPublicationError(detail: string) {
    matchError.value = translate("rom.match-media-publication-failed", {
      detail,
    });
    snackbar.error(matchError.value, { icon: "mdi-close-circle" });
  }

  return {
    matchError,
    resetMatchFeedback,
    showUpdateError,
    showMediaPublicationError,
  };
}

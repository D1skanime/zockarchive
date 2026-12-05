import { computed, ref } from "vue";

type Direction = "next" | "prev";

interface CarouselNavigationOptions<T> {
  items: () => readonly T[];
  modelValue: () => number;
  loop: () => boolean;
  fullscreen: () => boolean;
  emit: {
    (event: "update:modelValue", value: number): void;
    (event: "prev"): void;
    (event: "next"): void;
    (event: "close"): void;
  };
}

/** Keeps index, keyboard, and directional event behavior shared by both views. */
export function useCarouselNavigation<T>(
  options: CarouselNavigationOptions<T>,
) {
  const total = computed(() => options.items().length);
  const hasMany = computed(() => total.value > 1);
  const safeIndex = computed(() => {
    if (total.value === 0) return 0;
    return Math.max(0, Math.min(options.modelValue(), total.value - 1));
  });
  const activeItem = computed<T | undefined>(
    () => options.items()[safeIndex.value],
  );
  const direction = ref<Direction>("next");
  const transitionName = computed(() =>
    direction.value === "next" ? "r-carousel-next" : "r-carousel-prev",
  );

  function go(step: 1 | -1) {
    if (total.value === 0) return;
    direction.value = step === 1 ? "next" : "prev";
    let next = safeIndex.value + step;
    if (next < 0) {
      if (!options.loop()) return;
      next = total.value - 1;
    } else if (next >= total.value) {
      if (!options.loop()) return;
      next = 0;
    }
    if (next === safeIndex.value) return;
    if (step === 1) options.emit("next");
    else options.emit("prev");
    options.emit("update:modelValue", next);
  }

  function jumpTo(index: number) {
    if (index < 0 || index >= total.value || index === safeIndex.value) return;
    direction.value = index > safeIndex.value ? "next" : "prev";
    options.emit("update:modelValue", index);
  }

  function close() {
    options.emit("close");
  }

  function onKeydown(event: KeyboardEvent) {
    const target = event.target as HTMLElement | null;
    if (["INPUT", "TEXTAREA", "SELECT"].includes(target?.tagName ?? "")) return;

    switch (event.key) {
      case "ArrowRight":
        event.preventDefault();
        go(1);
        break;
      case "ArrowLeft":
        event.preventDefault();
        go(-1);
        break;
      case "Home":
        if (total.value > 0) {
          event.preventDefault();
          jumpTo(0);
        }
        break;
      case "End":
        if (total.value > 0) {
          event.preventDefault();
          jumpTo(total.value - 1);
        }
        break;
      case "Escape":
        if (options.fullscreen()) {
          event.preventDefault();
          close();
        }
        break;
    }
  }

  return {
    activeItem,
    close,
    go,
    hasMany,
    jumpTo,
    onKeydown,
    safeIndex,
    total,
    transitionName,
  };
}

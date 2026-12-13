import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { defineComponent, nextTick, ref } from "vue";
import { useResponsiveColumns } from ".";

type ResizeObserverCallback = ConstructorParameters<typeof ResizeObserver>[0];

class ControlledResizeObserver {
  static instances: ControlledResizeObserver[] = [];

  constructor(private readonly callback: ResizeObserverCallback) {
    ControlledResizeObserver.instances.push(this);
  }

  disconnect = vi.fn();
  observe = vi.fn();

  resize(width: number) {
    this.callback(
      [{ contentRect: { width } } as ResizeObserverEntry],
      this as unknown as ResizeObserver,
    );
  }
}

afterEach(() => {
  ControlledResizeObserver.instances = [];
  vi.unstubAllGlobals();
});

describe("useResponsiveColumns", () => {
  it("caps wide catalog columns and recalculates when the reactive cap changes", async () => {
    vi.stubGlobal("ResizeObserver", ControlledResizeObserver);
    const container = ref<HTMLElement | null>(null);
    const maxColumns = ref(4);
    let columns!: ReturnType<typeof useResponsiveColumns>["columns"];

    const wrapper = mount(
      defineComponent({
        setup() {
          ({ columns } = useResponsiveColumns(container, {
            cardWidth: 200,
            gap: 12,
            maxColumns: () => maxColumns.value,
          }));
          return { container };
        },
        template: '<div ref="container" />',
      }),
    );
    Object.defineProperty(wrapper.element, "clientWidth", { value: 3440 });

    const observer = ControlledResizeObserver.instances.at(-1);
    if (!observer) throw new Error("ResizeObserver was not attached");
    observer.resize(3440);
    expect(columns.value).toBe(4);

    maxColumns.value = 5;
    await nextTick();
    expect(columns.value).toBe(5);

    observer.resize(390);
    expect(columns.value).toBe(1);
    wrapper.unmount();
  });
});

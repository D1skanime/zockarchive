import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { defineComponent, nextTick } from "vue";
import { usePdfDocumentControls } from ".";

const ids = { zoomIn: "pdf-test-zoom-in", zoomOut: "pdf-test-zoom-out" };

const ControlsHarness = defineComponent({
  props: {
    onFocusChange: { type: Function, required: true },
  },
  setup(props) {
    return usePdfDocumentControls(
      ids,
      props.onFocusChange as (active: boolean) => void,
    );
  },
  template: "<div />",
});

function mountControls(onFocusChange = vi.fn()) {
  return {
    onFocusChange,
    wrapper: mount(ControlsHarness, { props: { onFocusChange } }),
  };
}

function addZoomControl(id: string, disabled = false) {
  const control = document.createElement("button");
  control.id = id;
  control.disabled = disabled;
  document.body.appendChild(control);
  return control;
}

afterEach(() => {
  document.getElementById(ids.zoomIn)?.remove();
  document.getElementById(ids.zoomOut)?.remove();
  vi.unstubAllGlobals();
});

describe("usePdfDocumentControls", () => {
  it("binds only the ready PDF.js application and removes the listener on cleanup", async () => {
    const on = vi.fn();
    const off = vi.fn();
    const container = document.createElement("div");
    container.id = "viewerContainer";
    const { wrapper } = mountControls();
    const controls = wrapper.vm;

    controls.afterCreated({});
    expect(on).not.toHaveBeenCalled();

    const application = {
      eventBus: { on, off },
      pdfViewer: { container, currentScale: 1.5 },
    };
    controls.pagesRendered(application);
    await nextTick();

    expect(on).toHaveBeenCalledWith("scalechanging", expect.any(Function));
    expect(controls.pdfReady).toBe(true);
    expect(controls.zoomPercent).toBe(150);

    wrapper.unmount();
    expect(off).toHaveBeenCalledWith("scalechanging", expect.any(Function));
  });

  it("routes zoom buttons only while the document context is active", () => {
    const zoomOut = addZoomControl(ids.zoomOut);
    const zoomIn = addZoomControl(ids.zoomIn);
    const zoomOutClick = vi.spyOn(zoomOut, "click");
    const zoomInClick = vi.spyOn(zoomIn, "click");
    const { wrapper } = mountControls();
    const controls = wrapper.vm;

    controls.setDocumentActive(true);
    window.dispatchEvent(
      new CustomEvent("gamepad:buttondown", { detail: { name: "x" } }),
    );
    window.dispatchEvent(
      new CustomEvent("gamepad:buttondown", { detail: { name: "y" } }),
    );
    expect(zoomOutClick).toHaveBeenCalledTimes(1);
    expect(zoomInClick).toHaveBeenCalledTimes(1);

    zoomOut.disabled = true;
    window.dispatchEvent(
      new CustomEvent("gamepad:buttondown", { detail: { name: "x" } }),
    );
    expect(zoomOutClick).toHaveBeenCalledTimes(1);

    controls.setDocumentActive(false);
    window.dispatchEvent(
      new CustomEvent("gamepad:buttondown", { detail: { name: "y" } }),
    );
    expect(zoomInClick).toHaveBeenCalledTimes(1);
    wrapper.unmount();
  });
});

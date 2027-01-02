import { MouseSensor } from "@dnd-kit/core";

export const HOLD_MS = 250;

/** Picks a card up when it's held or moved, whichever comes first. dnd-kit only offers one. */
export class HoldMouseSensor extends MouseSensor {
  constructor(props: ConstructorParameters<typeof MouseSensor>[0]) {
    super(props);
    // A slow click on the tick box is still a click. Moving the mouse from there does drag.
    const on = props.event.target;
    if (on instanceof Element && on.closest("[role=checkbox]")) return;
    // Private in dnd-kit's types. It clears `timeoutId` itself when the mouse is let go.
    const inner = this as unknown as {
      activated: boolean;
      timeoutId: ReturnType<typeof setTimeout> | null;
      handleStart: () => void;
    };
    inner.timeoutId = setTimeout(() => {
      if (!inner.activated) inner.handleStart();
    }, HOLD_MS);
  }
}

"use client";

import {
  type Modifier,
  TouchSensor,
  useSensor,
  useSensors,
} from "@dnd-kit/core";
import { type MouseEvent, useRef } from "react";
import { HOLD_MS, HoldMouseSensor } from "@/lib/hold-mouse-sensor";

/** Otherwise a card dragged past the edge makes the page longer, which then scrolls on. */
export const insideGrid: Modifier = ({
  transform,
  draggingNodeRect: shot,
  containerNodeRect: grid,
}) => {
  if (!shot || !grid) return transform;
  const within = (by: number, least: number, most: number) =>
    Math.min(Math.max(by, least), most);
  return {
    ...transform,
    x: within(transform.x, grid.left - shot.left, grid.right - shot.right),
    y: within(transform.y, grid.top - shot.top, grid.bottom - shot.bottom),
  };
};

/** For cards that are held and dragged, and can still be clicked. */
export function useHold() {
  const sensors = useSensors(
    useSensor(HoldMouseSensor, { activationConstraint: { distance: 8 } }),
    // A finger holds first, because without that it scrolls.
    useSensor(TouchSensor, {
      activationConstraint: { delay: HOLD_MS, tolerance: 8 },
    }),
  );
  // Letting go of a card that was picked up is no click on it.
  const pickedUpRef = useRef(false);

  const noClick = {
    onPointerDownCapture: () => {
      pickedUpRef.current = false;
    },
    onClickCapture: (event: MouseEvent) => {
      // A click with the keyboard has no `detail`.
      if (!pickedUpRef.current || !event.detail) return;
      event.preventDefault();
      event.stopPropagation();
    },
  };
  return { sensors, pickedUpRef, noClick };
}

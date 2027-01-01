import { type RefObject, useEffect, useRef, useState } from "react";
import { songLink } from "@/app/projects/actions";

const MAX_TRIES = 3;

/**
 * Keeps a song playable. Its link expires, and connections drop, so it gets a new link
 * a few times before the user hears about it. `onLost` is called each time the
 * sound stops for this.
 */
export function useSongLink(
  player: RefObject<HTMLAudioElement | null>,
  key: string,
  url: string,
  onLost: () => void,
) {
  const tries = useRef(0);
  const [src, setSrc] = useState(url);
  const [broken, setBroken] = useState(false);

  async function renew() {
    tries.current += 1;
    if (tries.current > MAX_TRIES) return setBroken(true);
    await new Promise((resolve) => setTimeout(resolve, 1000 * tries.current));
    const fresh = await songLink(key).catch(() => null);
    if (!fresh) return renew();
    onLost(); // A new link stops the sound, and starts from zero.
    setSrc(fresh);
  }

  // The song may have failed before this code was there to hear about it.
  const check = useRef(() => {});
  useEffect(() => {
    check.current = () => {
      if (player.current?.error) renew();
    };
  });
  useEffect(() => check.current(), []);

  return {
    broken,
    retry() {
      tries.current = 0;
      setBroken(false);
      renew();
    },
    audio: {
      ref: player,
      src,
      onLoadedData() {
        tries.current = 0;
        setBroken(false);
      },
      onError() {
        onLost();
        renew();
      },
    },
  };
}

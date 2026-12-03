import { useEffect, useRef, useState, type CSSProperties } from "react";
import type Hls from "hls.js";
import { filmSource } from "./Film";
export const filmTime = (s: number) =>
  Number.isFinite(s)
    ? `${Math.floor(Math.max(0, s) / 60)}:${String(Math.floor(Math.max(0, s)) % 60).padStart(2, "0")}`
    : "–:––";
// Keep a playable tail: an exact EOF seek can remain seeking in WebKit MSE.
// Completion still comes only from the native ended event.
export const seekTime = (t: number, d: number) =>
  Number.isFinite(t) && Number.isFinite(d) && d > 0
    ? Math.max(0, Math.min(d - Math.min(0.25, d / 4), t))
    : 0;
function Mark({ name }: { name: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      focusable="false"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.35"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {name === "play" ? (
        <path d="m8 5 11 7-11 7Z" />
      ) : name === "pause" ? (
        <path d="M8 5v14M16 5v14" />
      ) : name === "back" ? (
        <>
          <path d="M7 3 3 7l4 4M3 7h10a7 7 0 1 1-6 11" />
          <path d="m9.2 12.3 1.3-1.1v5M15 11.2c2 0 2 5 0 5s-2-5 0-5Z" />
        </>
      ) : name === "forward" ? (
        <>
          <path d="m17 3 4 4-4 4M21 7H11a7 7 0 1 0 6 11" />
          <path d="m9.2 12.3 1.3-1.1v5M15 11.2c2 0 2 5 0 5s-2-5 0-5Z" />
        </>
      ) : name === "sound" || name === "mute" ? (
        <>
          <path d="M3 9h4l5-4v14l-5-4H3Z" />
          {name === "sound" ? (
            <path d="M16 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14" />
          ) : (
            <path d="m16 9 5 6m0-6-5 6" />
          )}
        </>
      ) : name === "full" ? (
        <path d="M3 8V3h5m8 0h5v5M3 16v5h5m8 0h5v-5" />
      ) : (
        <path d="M8 3v5H3m18 0h-5V3M3 16h5v5m8 0v-5h5" />
      )}
    </svg>
  );
}
/** Native media events own transport. Only decoded presentation removes the poster. */
export function FloatingFilm({
  source = filmSource,
  poster = "/media/film/home-cover-ricci-portrait-v1.webp",
}: {
  source?: (s: AbortSignal) => Promise<{ mp4: string; hls?: string }>;
  poster?: string;
}) {
  const video = useRef<HTMLVideoElement>(null),
    shell = useRef<HTMLElement>(null),
    fullButton = useRef<HTMLButtonElement>(null),
    stream = useRef<Hls | null>(null),
    abort = useRef<AbortController | null>(null),
    wanted = useRef(false),
    ready = useRef(false),
    pending = useRef(false),
    finished = useRef(false),
    frame = useRef<number | null>(null),
    alive = useRef(true);
  const [playing, setPlaying] = useState(false),
    [loading, setLoading] = useState(false),
    [decoded, setDecoded] = useState(false),
    [error, setError] = useState(false),
    [notice, setNotice] = useState("");
  const [time, setTime] = useState(0),
    [duration, setDuration] = useState(0),
    [muted, setMuted] = useState(false),
    [buffered, setBuffered] = useState(0),
    [fullscreen, setFullscreen] = useState(false),
    [expanded, setExpanded] = useState(false);
  const fail = () => {
    if (!alive.current) return;
    wanted.current = false;
    pending.current = false;
    if (video.current) {
      cancelFrame(video.current);
      video.current.pause();
    }
    stream.current?.stopLoad();
    setLoading(false);
    setError(true);
    setNotice("");
  };
  const cancelFrame = (v: HTMLVideoElement) => {
    if (frame.current !== null) v.cancelVideoFrameCallback?.(frame.current);
    frame.current = null;
  };
  const awaitFrame = (v: HTMLVideoElement) => {
    if (!v.requestVideoFrameCallback || frame.current !== null) return;
    frame.current = v.requestVideoFrameCallback(() => {
      frame.current = null;
      if (!alive.current || finished.current) return;
      setDecoded(true);
      setLoading(false);
      setNotice("");
    });
  };
  const play = async () => {
    const v = video.current;
    if (!v || !wanted.current || !alive.current) return;
    if (!decoded) awaitFrame(v);
    stream.current?.startLoad(v.currentTime, true);
    try {
      await v.play();
      if (!wanted.current) v.pause();
    } catch {
      if (alive.current && wanted.current) {
        wanted.current = false;
        setLoading(false);
        setNotice("Playback did not start. Press play to retry.");
      }
    }
  };
  const initialize = async () => {
    if (pending.current) return;
    pending.current = true;
    setLoading(true);
    setError(false);
    setNotice("Loading film");
    const c = new AbortController();
    abort.current?.abort();
    abort.current = c;
    try {
      const urls = await source(c.signal);
      if (c.signal.aborted) return;
      const v = video.current!;
      const start = () => {
        if (c.signal.aborted) return;
        pending.current = false;
        ready.current = true;
        if (wanted.current) void play();
      };
      if (urls.hls) {
        const { default: Player } = await import("hls.js");
        if (c.signal.aborted) return;
        if (Player.isSupported()) {
          const h = new Player({
            capLevelToPlayerSize: true,
            maxBufferLength: 20,
            maxMaxBufferLength: 30,
            backBufferLength: 10,
            autoStartLoad: false,
          });
          stream.current = h;
          h.on(Player.Events.MEDIA_ATTACHED, () => h.loadSource(urls.hls!));
          h.on(Player.Events.MANIFEST_PARSED, start);
          h.on(Player.Events.ERROR, (_e, d) => {
            if (d.fatal) fail();
          });
          h.attachMedia(v);
        } else {
          v.src = v.canPlayType("application/vnd.apple.mpegurl")
            ? urls.hls
            : urls.mp4;
          start();
        }
      } else {
        v.src = urls.mp4;
        start();
      }
    } catch {
      if (!c.signal.aborted) fail();
    }
  };
  const toggle = () => {
    const v = video.current!;
    if (wanted.current) {
      wanted.current = false;
      v.pause();
      stream.current?.stopLoad();
      setLoading(false);
      setNotice("");
      return;
    }
    wanted.current = true;
    if (error) {
      abort.current?.abort();
      stream.current?.destroy();
      stream.current = null;
      ready.current = false;
      pending.current = false;
      v.removeAttribute("src");
      setDecoded(false);
      setTime(0);
      setDuration(0);
      setBuffered(0);
      cancelFrame(v);
    }
    if (finished.current || v.ended) {
      v.currentTime = 0;
      finished.current = false;
    }
    if (ready.current) void play();
    else void initialize();
  };
  const seek = (t: number) => {
    const v = video.current!;
    if (!Number.isFinite(v.duration) || v.duration <= 0) return;
    try {
      const position = seekTime(t, v.duration);
      v.currentTime = position;
      if (finished.current) {
        finished.current = false;
        awaitFrame(v);
      }
      // A controlled range must retain the native seek immediately, before its
      // later timeupdate; otherwise the following change event seeks backwards.
      setTime(v.currentTime);
      stream.current?.startLoad(position, true);
    } catch {
      setNotice("Seeking is not yet available.");
    }
  };
  const full = async () => {
    try {
      if (document.fullscreenElement) {
        await document.exitFullscreen();
        return;
      }
      if (expanded) {
        setExpanded(false);
        fullButton.current?.focus();
        return;
      }
      if (shell.current?.requestFullscreen) {
        await shell.current.requestFullscreen();
        return;
      }
      const v = video.current as HTMLVideoElement & {
        webkitEnterFullscreen?: () => void;
      };
      if (v.webkitEnterFullscreen && ready.current) {
        v.webkitEnterFullscreen();
        return;
      }
    } catch {
      /* Same media element and time are retained in presentation fullscreen. */
    }
    setExpanded(true);
  };
  useEffect(() => {
    alive.current = true;
    const v = video.current!;
    const changed = () => {
      setFullscreen(document.fullscreenElement === shell.current);
      if (!document.fullscreenElement)
        fullButton.current?.focus({ preventScroll: true });
    };
    const nativeEnd = () => fullButton.current?.focus({ preventScroll: true });
    const hidden = () => {
      if (document.hidden) {
        wanted.current = false;
        v.pause();
        stream.current?.stopLoad();
        setLoading(false);
      }
    };
    document.addEventListener("fullscreenchange", changed);
    document.addEventListener("visibilitychange", hidden);
    v.addEventListener("webkitendfullscreen", nativeEnd);
    return () => {
      alive.current = false;
      abort.current?.abort();
      wanted.current = false;
      v.pause();
      stream.current?.destroy();
      stream.current = null;
      cancelFrame(v);
      document.removeEventListener("fullscreenchange", changed);
      document.removeEventListener("visibilitychange", hidden);
      v.removeEventListener("webkitendfullscreen", nativeEnd);
    };
  }, []);
  useEffect(() => {
    if (!expanded) return;
    const prior = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    fullButton.current?.focus();
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setExpanded(false);
        fullButton.current?.focus();
      }
      if (e.key === "Tab") {
        const a = Array.from(
          shell.current!.querySelectorAll<HTMLElement>(
            "button:not([disabled]),input:not([disabled]),summary",
          ),
        );
        const i = a.indexOf(document.activeElement as HTMLElement);
        if (e.shiftKey && i <= 0) {
          e.preventDefault();
          a.at(-1)?.focus();
        } else if (!e.shiftKey && i === a.length - 1) {
          e.preventDefault();
          a[0]?.focus();
        }
      }
    };
    document.addEventListener("keydown", key);
    return () => {
      document.body.style.overflow = prior;
      document.removeEventListener("keydown", key);
    };
  }, [expanded]);
  return (
    <section
      ref={shell}
      className="floating-film"
      data-expanded={expanded}
      role={expanded ? "dialog" : undefined}
      aria-modal={expanded ? true : undefined}
      aria-label="Nisayon film"
    >
      <div className="floating-picture" data-frame-ready={decoded}>
        <video
          ref={video}
          playsInline
          preload="none"
          poster={poster}
          aria-label="Nisayon film"
          aria-describedby="home-film-about"
          onPlay={() => {
            wanted.current = true;
            setPlaying(true);
            setError(false);
          }}
          onPause={(event) => {
            wanted.current = false;
            setPlaying(false);
            setLoading(false);
            if (!finished.current) setTime(event.currentTarget.currentTime);
          }}
          onEnded={(event) => {
            wanted.current = false;
            finished.current = true;
            cancelFrame(event.currentTarget);
            setPlaying(false);
            setLoading(false);
            setDecoded(false);
            setTime(0);
            setNotice("");
          }}
          onLoadedMetadata={(e) =>
            setDuration(
              Number.isFinite(e.currentTarget.duration)
                ? e.currentTarget.duration
                : 0,
            )
          }
          onDurationChange={(e) =>
            setDuration(
              Number.isFinite(e.currentTarget.duration)
                ? e.currentTarget.duration
                : 0,
            )
          }
          onTimeUpdate={(e) => {
            if (!finished.current) setTime(e.currentTarget.currentTime);
          }}
          onSeeked={(e) => {
            if (!e.currentTarget.requestVideoFrameCallback && !finished.current)
              setDecoded(true);
          }}
          onVolumeChange={(e) => setMuted(e.currentTarget.muted)}
          onProgress={(e) => {
            const v = e.currentTarget;
            if (v.buffered.length)
              setBuffered(v.buffered.end(v.buffered.length - 1));
          }}
          onLoadedData={(e) => {
            const v = e.currentTarget;
            if (!v.requestVideoFrameCallback && v.readyState >= 2)
              requestAnimationFrame(() => {
                if (alive.current && !finished.current && v.readyState >= 2) setDecoded(true);
              });
          }}
          onWaiting={() => {
            if (wanted.current) setLoading(true);
          }}
          onPlaying={(e) => {
            if (!e.currentTarget.requestVideoFrameCallback && !finished.current)
              setDecoded(true);
            setLoading(false);
            setNotice("");
          }}
          onError={fail}
        />
        <img
          className="floating-poster"
          src={poster}
          alt=""
          aria-hidden="true"
          fetchPriority="high"
        />
        {error ? (
          <div className="floating-error" role="alert">
            <p>The film could not load.</p>
            <button onClick={toggle}>Try again</button>
          </div>
        ) : null}
        <p className="film-announcement" role="status" aria-live="polite">
          {notice || (loading ? "Buffering film" : "")}
        </p>
      </div>
      <div className="film-console">
        <div className="film-transport" role="group" aria-label="Playback">
          <button
            onClick={() => seek((video.current?.currentTime ?? time) - 10)}
            disabled={!duration}
            aria-label="Back 10 seconds"
          >
            <Mark name="back" />
          </button>
          <button
            onClick={toggle}
            aria-label={playing || loading ? "Pause film" : "Play film"}
          >
            <Mark name={playing || loading ? "pause" : "play"} />
          </button>
          <button
            onClick={() => seek((video.current?.currentTime ?? time) + 10)}
            disabled={!duration}
            aria-label="Forward 10 seconds"
          >
            <Mark name="forward" />
          </button>
        </div>
        <div className="film-timeline">
          <input
            type="range"
            aria-label="Film position"
            aria-valuetext={`${filmTime(time)} of ${filmTime(duration)}`}
            min="0"
            max={duration || 1}
            step="0.1"
            value={Math.min(time, duration || 1)}
            disabled={!duration}
            onChange={(e) => seek(Number(e.currentTarget.value))}
            style={
              {
                "--progress": `${duration ? (time / duration) * 100 : 0}%`,
                "--buffered": `${duration ? (buffered / duration) * 100 : 0}%`,
              } as CSSProperties
            }
          />
          <span className="film-time" aria-hidden="true">
            {filmTime(time)}
            <span> / {duration ? filmTime(duration) : "–:––"}</span>
          </span>
        </div>
        <div
          className="film-options"
          role="group"
          aria-label="Sound and fullscreen"
        >
          <button
            aria-label={muted ? "Unmute film" : "Mute film"}
            aria-pressed={muted}
            onClick={() => {
              const v = video.current!;
              v.muted = !v.muted;
            }}
          >
            <Mark name={muted ? "mute" : "sound"} />
          </button>
          <button
            ref={fullButton}
            onClick={() => void full()}
            aria-label={
              fullscreen || expanded ? "Exit fullscreen" : "Fullscreen film"
            }
          >
            <Mark name={fullscreen || expanded ? "exit" : "full"} />
          </button>
        </div>
      </div>
      <details className="home-film-about" id="home-film-about">
        <summary>About the film</summary>
        <p>
          Generated scenes illustrate Nisayon’s research direction. They do not
          demonstrate validated hardware or measured robot performance.
        </p>
      </details>
    </section>
  );
}

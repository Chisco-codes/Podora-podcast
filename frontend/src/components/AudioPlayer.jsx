import { useEffect, useRef, useState } from "react";
import "./AudioPlayer.css";
import VideoPanel from "./VideoPanel";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const SPEEDS = [0.75, 1, 1.25, 1.5, 1.75, 2];

function readSaved(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
}

function save(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage can be unavailable; playback still works.
  }
}

function savePosition(id, seconds) {
  const positions = readSaved("podora:positions", {});
  if (seconds > 0) positions[id] = Math.floor(seconds);
  else delete positions[id];
  save("podora:positions", positions);
}

function formatTime(seconds) {
  const total = Math.floor(seconds || 0);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = String(total % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${s}` : `${m}:${s}`;
}

function AudioPlayer({
  episode,
  onClose,
  onTrackEvent,
  episodes,
  podcasts,
  onChangeEpisode,
  onRequestNext,
  autoPlay = true,
  onOpenShow,
  onPlayingChange,
}) {
  const audioRef = useRef(null);
  const loadedIdRef = useRef(null);
  const lastSavedRef = useRef(0);
  const lastTrackedRef = useRef(0);
  const waitingForNextRef = useRef(false);

  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [expanded, setExpanded] = useState(false);
  const [tucked, setTucked] = useState(false);
  const [videoId, setVideoId] = useState(null);
  const [watching, setWatching] = useState(false);
  const [failed, setFailed] = useState(false);
  const [speed, setSpeed] = useState(() => readSaved("podora:speed", 1));
  const [volume, setVolume] = useState(() => readSaved("podora:volume", 1));

  const index = episodes?.findIndex((item) => item.id === episode?.id) ?? -1;
  const previousEpisode = index > 0 ? episodes[index - 1] : null;
  const nextEpisode =
    index >= 0 && index < episodes.length - 1 ? episodes[index + 1] : null;

  const podcast = podcasts?.find((item) => item.id === episode?.podcast_id);
  const artwork = episode?.podcast_image_url || podcast?.artwork_url;
  const showName = episode?.podcast_title || podcast?.title || "";

  useEffect(() => {
    loadedIdRef.current = null;
    lastSavedRef.current = 0;
    lastTrackedRef.current = 0;
    waitingForNextRef.current = false;
    setCurrentTime(0);
    setDuration(0);
    setIsPlaying(false);
    setFailed(false);

    const audio = audioRef.current;
    if (audio) {
      audio.load();
      // A restored episode waits for the listener to press play
      if (autoPlay) audio.play().catch(() => {});
    }
  }, [episode?.id]);

  // The next page of episodes arrived after we asked for it
  useEffect(() => {
    if (waitingForNextRef.current && nextEpisode) {
      waitingForNextRef.current = false;
      onChangeEpisode(nextEpisode);
    }
  }, [nextEpisode, onChangeEpisode]);

  useEffect(() => {
    if (audioRef.current) audioRef.current.volume = volume;
  }, [volume, episode?.id]);

  useEffect(() => {
    if (!expanded) return undefined;
    const close = (event) => event.key === "Escape" && setExpanded(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [expanded]);

  // Leave room under the page so the player never hides the last items
  useEffect(() => {
    if (!episode) return undefined;
    document.body.classList.add("has-player");
    return () => document.body.classList.remove("has-player");
  }, [episode]);

  // Shrink out of the way as soon as the listener starts typing a search
  useEffect(() => {
    const onFocus = (event) => {
      if (event.target.matches('input[type="search"], input[type="text"]')) {
        setTucked(true);
      }
    };
    document.addEventListener("focusin", onFocus);
    return () => document.removeEventListener("focusin", onFocus);
  }, []);

  useEffect(() => {
    onPlayingChange?.(isPlaying);
  }, [isPlaying, onPlayingChange]);

  // Lets episode lists pause and resume the current episode
  useEffect(() => {
    const toggle = () => togglePlay();
    window.addEventListener("podora:toggle", toggle);
    return () => window.removeEventListener("podora:toggle", toggle);
  }, []);

  // Audio is the default; ask whether this episode also has a video
  useEffect(() => {
    setVideoId(null);
    setWatching(false);
    if (!episode?.id) return undefined;

    const controller = new AbortController();
    fetch(`${API_URL}/videos/${episode.id}`, { signal: controller.signal })
      .then((response) => (response.ok ? response.json() : null))
      .then((data) => setVideoId(data?.video_id ?? null))
      .catch(() => {});
    return () => controller.abort();
  }, [episode?.id]);

  function watchVideo() {
    audioRef.current?.pause();
    setWatching(true);
  }

  function openShow() {
    setExpanded(false);
    onOpenShow?.(podcast);
  }

  function playNext() {
    if (nextEpisode) {
      onChangeEpisode(nextEpisode);
    } else if (onRequestNext) {
      waitingForNextRef.current = true;
      onRequestNext();
    }
  }

  function playPrevious() {
    if (previousEpisode) onChangeEpisode(previousEpisode);
  }

  function togglePlay() {
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.paused) audio.play().catch(() => {});
    else audio.pause();
  }

  function seekTo(time) {
    const audio = audioRef.current;
    if (!audio || !duration) return;
    audio.currentTime = Math.min(Math.max(time, 0), duration);
    setCurrentTime(audio.currentTime);
  }

  function skip(seconds) {
    seekTo((audioRef.current?.currentTime ?? 0) + seconds);
  }

  // Lock screen and headphone buttons, where the browser supports them
  useEffect(() => {
    if (!episode || !("mediaSession" in navigator)) return;

    navigator.mediaSession.metadata = new window.MediaMetadata({
      title: episode.title,
      artist: showName,
      artwork: artwork ? [{ src: artwork }] : [],
    });

    const actions = {
      play: togglePlay,
      pause: togglePlay,
      seekbackward: () => skip(-15),
      seekforward: () => skip(30),
      previoustrack: previousEpisode ? playPrevious : null,
      nexttrack: playNext,
    };

    Object.entries(actions).forEach(([name, handler]) => {
      try {
        navigator.mediaSession.setActionHandler(name, handler);
      } catch {
        // Some browsers don't support every action.
      }
    });
  });

  if (!episode) return null;

  function track(type, value) {
    onTrackEvent?.({
      event_type: type,
      episode_id: episode.id,
      podcast_id: episode.podcast_id ?? null,
      source: "audio_player",
      value,
    });
  }

  function handleLoadedMetadata() {
    const audio = audioRef.current;
    loadedIdRef.current = episode.id;
    setDuration(Number.isFinite(audio.duration) ? audio.duration : 0);
    audio.playbackRate = speed;

    const saved = readSaved("podora:positions", {})[episode.id];
    if (saved && saved < audio.duration - 15) audio.currentTime = saved;
  }

  function remember() {
    if (loadedIdRef.current !== episode.id) return;
    savePosition(episode.id, audioRef.current.currentTime);
  }

  function handleTimeUpdate() {
    const time = audioRef.current.currentTime;
    setCurrentTime(time);

    if (Math.abs(time - lastSavedRef.current) >= 5) {
      lastSavedRef.current = time;
      remember();
    }

    if (time - lastTrackedRef.current >= 30) {
      lastTrackedRef.current = time;
      track("audio_progress", time);
    }
  }

  function handleEnded() {
    setIsPlaying(false);
    savePosition(episode.id, 0);
    track("audio_complete", audioRef.current.duration);
    playNext();
  }

  function changeSpeed(event) {
    const value = Number(event.target.value);
    setSpeed(value);
    save("podora:speed", value);
    if (audioRef.current) audioRef.current.playbackRate = value;
  }

  function changeVolume(event) {
    const value = Number(event.target.value);
    setVolume(value);
    save("podora:volume", value);
  }

  const percent = duration ? (currentTime / duration) * 100 : 0;

  const mini = tucked && !expanded;

  return (
    <div
      data-tucked={mini}
      className={expanded ? "player is-expanded" : "player"}
      role="region"
      aria-label="Audio player"
    >
      <audio
        ref={audioRef}
        src={episode.media_url}
        onLoadedMetadata={handleLoadedMetadata}
        onTimeUpdate={handleTimeUpdate}
        onPlay={() => {
          setWatching(false);
          setIsPlaying(true);
          setFailed(false);
          track("audio_play", audioRef.current.currentTime);
        }}
        onPause={() => {
          setIsPlaying(false);
          remember();
          track("audio_pause", audioRef.current.currentTime);
        }}
        onEnded={handleEnded}
        onError={() => setFailed(true)}
      />

      <div className="player-top">
        <div className="player-info">
          <button type="button" className="player-art"
            onClick={() => (mini ? setTucked(false) : setExpanded(!expanded))}
            aria-label={mini ? "Show player" : expanded ? "Minimise player" : "Open player"}>
            {artwork ? <img src={artwork} alt="" /> : "♪"}
          </button>
          <span>
            <button type="button" className="player-title"
              onClick={() => setExpanded(!expanded)}>
              {episode.title}
            </button>
            {failed ? (
              <small>Couldn’t play this episode</small>
            ) : (
              podcast && onOpenShow && (
                <button type="button" className="player-show" onClick={openShow}>
                  {showName} ›
                </button>
              )
            )}
          </span>
        </div>

        <div className="player-buttons">
          <button type="button" className="player-extra" onClick={playPrevious}
            disabled={!previousEpisode} aria-label="Previous episode">⏮</button>
          <button type="button" className="player-extra" onClick={() => skip(-15)}
            aria-label="Back 15 seconds">−15</button>
          <button type="button" className="player-play" onClick={togglePlay}
            aria-label={isPlaying ? "Pause" : "Play"}>
            {isPlaying ? "❚❚" : "▶"}
          </button>
          <button type="button" className="player-extra" onClick={() => skip(30)}
            aria-label="Forward 30 seconds">+30</button>
          <button type="button" onClick={playNext} aria-label="Next episode">⏭</button>
          {!expanded && (
            <button type="button" onClick={() => setTucked(true)}
              aria-label="Hide player">▾</button>
          )}
          <button type="button" onClick={onClose} aria-label="Close player">×</button>
        </div>
      </div>

      {videoId && !mini && (
        <button type="button" className="player-watch" onClick={watchVideo}>
          ▷ Watch video
        </button>
      )}

      {watching && videoId && (
        <VideoPanel videoId={videoId} title={episode.title}
          onClose={() => setWatching(false)} />
      )}

      <div className="player-timeline">
        <span>{formatTime(currentTime)}</span>
        <input type="range" min="0" max={duration || 0} step="1"
          value={Math.min(currentTime, duration || 0)}
          onChange={(event) => seekTo(Number(event.target.value))}
          aria-label="Seek" style={{ "--percent": `${percent}%` }} />
        <span>{formatTime(duration)}</span>
      </div>

      {expanded && (
        <div className="player-settings">
          <label>
            Speed
            <select value={speed} onChange={changeSpeed}>
              {SPEEDS.map((value) => (
                <option key={value} value={value}>{value}×</option>
              ))}
            </select>
          </label>
          <label>
            Volume
            <input type="range" min="0" max="1" step="0.05"
              value={volume} onChange={changeVolume} />
          </label>
          <button type="button" onClick={() => setExpanded(false)}>Minimise</button>
        </div>
      )}
    </div>
  );
}

export default AudioPlayer;

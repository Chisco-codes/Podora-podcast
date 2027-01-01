import { useEffect, useRef, useState } from "react";
import "./PodcastPage.css";

function details(episode) {
  const parts = [];
  if (episode.published) {
    parts.push(new Date(episode.published).toLocaleDateString("en-US", {
      month: "short", day: "numeric", year: "numeric",
    }));
  }
  const minutes = Math.round(episode.duration_minutes || 0);
  if (minutes) parts.push(`${minutes} min`);
  if (Number(episode.episode_number) > 0) parts.push(`Episode ${episode.episode_number}`);
  return parts.join(" · ");
}

function PodcastPage({
  podcast, apiUrl, currentId, isPlaying, onBack, onPlay, onOpenEpisode,
}) {
  const [expanded, setExpanded] = useState(false);
  const [input, setInput] = useState("");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("");
  const [episodes, setEpisodes] = useState([]);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState("loading");
  const [attempt, setAttempt] = useState(0);
  const [offset, setOffset] = useState(0);
  const usedSort = useRef("");

  // Wait for a short pause in typing before searching
  useEffect(() => {
    const timer = setTimeout(() => {
      setQuery(input.trim());
      setOffset(0);
    }, 300);
    return () => clearTimeout(timer);
  }, [input]);

  useEffect(() => {
    const controller = new AbortController();
    const params = new URLSearchParams({ q: query, sort, offset, limit: 30 });
    setStatus("loading");
    if (offset === 0) setEpisodes([]);

    fetch(`${apiUrl}/podcasts/${podcast.id}/list?${params}`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(response.status);
        return response.json();
      })
      .then((data) => {
        usedSort.current = data.sort;
        setTotal(data.total);
        setEpisodes((current) =>
          offset === 0 ? data.results : [...current, ...data.results]
        );
        setStatus("ready");
      })
      .catch((error) => {
        if (error.name !== "AbortError") setStatus("error");
      });

    return () => controller.abort();
  }, [apiUrl, podcast.id, query, sort, offset, attempt]);

  const isLong = (podcast.description?.length || 0) > 180;

  return (
    <section className="show">
      <button type="button" className="back-button" onClick={onBack}>
        ← Back to discovery
      </button>

      <header className="show-header">
        {podcast.artwork_url ? (
          <img src={podcast.artwork_url} alt="" />
        ) : (
          <span className="show-no-art">♪</span>
        )}
        <div>
          <h1>{podcast.title}</h1>
          {podcast.category_name && <small>{podcast.category_name}</small>}
        </div>
      </header>

      <p className={isLong && !expanded ? "show-about is-short" : "show-about"}>
        {podcast.description}
      </p>
      {isLong && (
        <button type="button" className="show-link" aria-expanded={expanded}
          onClick={() => setExpanded(!expanded)}>
          {expanded ? "Show less" : "Read more"}
        </button>
      )}

      <div className="show-tools">
        <input type="search" value={input} placeholder="Search this show"
          aria-label="Search this show"
          onChange={(event) => setInput(event.target.value)} />
        <select value={sort || usedSort.current || "newest"} aria-label="Sort episodes"
          onChange={(event) => {
            setSort(event.target.value);
            setOffset(0);
          }}>
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
        </select>
      </div>

      {status !== "error" && (
        <p className="show-count">
          {status === "loading" && offset === 0
            ? "Loading…"
            : `${total} ${total === 1 ? "episode" : "episodes"}${query ? " found" : ""}`}
        </p>
      )}

      <ul className="show-list">
        {episodes.map((episode) => {
          const active = episode.id === currentId;
          const playing = active && isPlaying;
          return (
            <li key={episode.id} className={active ? "is-active" : ""}>
              <button type="button" className="show-play"
                aria-label={`${playing ? "Pause" : "Play"} ${episode.title}`}
                onClick={() =>
                  active
                    ? window.dispatchEvent(new Event("podora:toggle"))
                    : onPlay(episode, episodes)
                }>
                {playing ? "❚❚" : "▶"}
              </button>
              <div>
                <button type="button" className="show-title"
                  onClick={() => onOpenEpisode(episode)}>
                  {episode.title}
                </button>
                <p>{episode.description}</p>
                <small>{details(episode)}</small>
              </div>
            </li>
          );
        })}
      </ul>

      {status === "error" && (
        <p className="show-status" role="alert">
          We couldn’t load episodes.{" "}
          <button type="button" className="show-link"
            onClick={() => setAttempt(attempt + 1)}>
            Try again
          </button>
        </p>
      )}

      {status === "ready" && episodes.length < total && (
        <button type="button" className="show-more"
          onClick={() => setOffset(episodes.length)}>
          Load more
        </button>
      )}
    </section>
  );
}

export default PodcastPage;
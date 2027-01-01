import { useCallback, useEffect, useState } from "react";
import "./LatestEpisodes.css";

const PAGE = 12;

function dayGroup(published) {
  const midnight = (date) => new Date(date).setHours(0, 0, 0, 0);
  const days = Math.round((midnight(Date.now()) - midnight(published)) / 86400000);
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  return days < 7 ? "This week" : "Earlier";
}

function details(episode) {
  const date = new Date(episode.published).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
  });
  const minutes = Math.round(episode.duration_minutes || 0);
  return minutes ? `${date} · ${minutes} min` : date;
}

function Row({ episode, active, playing, onPlay, onOpen }) {
  const [imageFailed, setImageFailed] = useState(false);
  const isPlaying = active && playing;

  return (
    <li className={active ? "latest-row is-active" : "latest-row"}>
      {episode.podcast_image_url && !imageFailed ? (
        <img src={episode.podcast_image_url} alt="" loading="lazy"
          onError={() => setImageFailed(true)} />
      ) : (
        <span className="latest-no-art">♪</span>
      )}

      <div className="latest-text">
        <small>{episode.podcast_title}</small>
        <button type="button" onClick={() => onOpen(episode)}>
          {episode.title}
        </button>
        <p>{episode.description}</p>
        <small>{details(episode)}</small>
      </div>

      <button type="button" className="latest-play"
        onClick={() =>
          active
            ? window.dispatchEvent(new Event("podora:toggle"))
            : onPlay(episode)
        }
        aria-label={`${isPlaying ? "Pause" : "Play"} ${episode.title}`}>
        {isPlaying ? "❚❚" : "▶"}
      </button>
    </li>
  );
}

function LatestEpisodes({ apiUrl, currentId, isPlaying, onPlay, onOpen }) {
  const [episodes, setEpisodes] = useState([]);
  const [hasMore, setHasMore] = useState(false);
  const [status, setStatus] = useState("loading");

  const load = useCallback(
    async (offset) => {
      setStatus("loading");
      try {
        const response = await fetch(
          `${apiUrl}/episodes/latest?limit=${PAGE}&offset=${offset}`
        );
        if (!response.ok) throw new Error(response.status);
        const data = await response.json();

        setEpisodes((current) => {
          if (offset === 0) return data.results;
          const seen = new Set(current.map((item) => item.id));
          return [...current, ...data.results.filter((item) => !seen.has(item.id))];
        });
        setHasMore(data.has_more);
        setStatus("ready");
      } catch {
        setStatus("error");
      }
    },
    [apiUrl]
  );

  useEffect(() => {
    load(0);
  }, [load]);

  const groups = new Map();
  episodes.forEach((episode) => {
    const name = dayGroup(episode.published);
    groups.set(name, [...(groups.get(name) || []), episode]);
  });

  return (
    <div className="latest">
      {[...groups].map(([name, items]) => (
        <section key={name}>
          <h3>{name}</h3>
          <ul>
            {items.map((episode) => (
              <Row key={episode.id} episode={episode}
                active={episode.id === currentId} playing={isPlaying}
                onPlay={(item) => onPlay(item, episodes)} onOpen={onOpen} />
            ))}
          </ul>
        </section>
      ))}

      {status === "loading" && <p className="latest-status">Loading episodes…</p>}

      {status === "error" && (
        <p className="latest-status">
          We couldn’t load episodes.{" "}
          <button type="button" onClick={() => load(episodes.length)}>Try again</button>
        </p>
      )}

      {status === "ready" && episodes.length === 0 && (
        <p className="latest-status">No new episodes yet.</p>
      )}

      {status === "ready" && hasMore && (
        <button type="button" className="latest-more"
          onClick={() => load(episodes.length)}>
          Load more
        </button>
      )}
    </div>
  );
}

export default LatestEpisodes;
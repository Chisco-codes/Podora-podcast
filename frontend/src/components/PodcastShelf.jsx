import { useRef, useState } from "react";

function PodcastCard({ podcast, onOpen }) {
  const [imageFailed, setImageFailed] = useState(false);

  return (
    <button
      type="button"
      className="shelf-card"
      onClick={() => onOpen(podcast)}
    >
      <span className="shelf-artwork">
        {podcast.artwork_url && !imageFailed ? (
          <img
            src={podcast.artwork_url}
            alt=""
            loading="lazy"
            onError={() => setImageFailed(true)}
          />
        ) : (
          <span>PODCAST</span>
        )}
      </span>
      <span className="shelf-title">{podcast.title}</span>
      <span className="shelf-description">{podcast.description}</span>
    </button>
  );
}

// layout="row" scrolls sideways; layout="grid" shows every card
function PodcastShelf({ title, podcasts, onOpen, onSeeAll, layout = "row" }) {
  const trackRef = useRef(null);

  function scroll(direction) {
    const track = trackRef.current;
    track.scrollBy({
      left: direction * track.clientWidth,
      behavior: "smooth",
    });
  }

  return (
    <div className="shelf">
      <div className="shelf-heading">
        <h3>{title}</h3>

        {layout === "row" && (
          <div className="shelf-controls">
            {onSeeAll && (
              <button type="button" onClick={onSeeAll}>
                See all {podcasts.length}
              </button>
            )}
            <button type="button" aria-label={`Scroll ${title} back`} onClick={() => scroll(-1)}>
              ←
            </button>
            <button type="button" aria-label={`Scroll ${title} forward`} onClick={() => scroll(1)}>
              →
            </button>
          </div>
        )}
      </div>

      <div className={`shelf-${layout}`} ref={trackRef}>
        {podcasts.map((podcast) => (
          <PodcastCard key={podcast.id} podcast={podcast} onOpen={onOpen} />
        ))}
      </div>
    </div>
  );
}

export default PodcastShelf;
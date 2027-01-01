import "./VideoPanel.css";

function VideoPanel({ videoId, title, onClose }) {
  return (
    <div className="video-panel" role="dialog" aria-label={`Video: ${title}`}>
      <div className="video-box">
        <button type="button" onClick={onClose}>Back to audio ×</button>
        <iframe
          src={`https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1&rel=0&playsinline=1`}
          title={title}
          allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
          referrerPolicy="strict-origin-when-cross-origin"
          allowFullScreen
        />
        <a href={`https://www.youtube.com/watch?v=${videoId}`} target="_blank" rel="noreferrer">
          Open on YouTube
        </a>
      </div>
    </div>
  );
}

export default VideoPanel;

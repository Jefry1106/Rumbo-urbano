export default function Hero({ view }) {
  return (
    <section className="intro-band" id="inicio">
      <div className="intro-copy">
        <p className="kicker"><span /> MOVILIDAD URBANA · BOGOTÁ</p>
        <h1>{view === 'history' ? <>Tus trayectos,<br /><em>en un solo lugar.</em></> : <>Encuentra tu ruta.<br /><em>Haz tuya la ciudad.</em></>}</h1>
        <p className="intro-description">Cuéntanos a dónde necesitas llegar. Combinamos tus preferencias con datos de mapas para darte una orientación clara.</p>
        <div className="intro-facts"><span><b>01</b> Describe tu viaje</span><span className="fact-divider" /><span><b>02</b> Revisa opciones</span></div>
      </div>
      <div className="route-sketch" aria-label="Ilustración abstracta de un recorrido urbano">
        <div className="map-grid" />
        <svg className="route-line" viewBox="0 0 440 250" role="img" aria-hidden="true">
          <path d="M69 184 C115 184 105 117 168 117 S224 166 271 126 S319 55 374 63" />
        </svg>
        <span className="route-point point-origin"><i /> <b>ORIGEN</b></span>
        <span className="route-point point-mid"><i /></span>
        <span className="route-point point-destination"><i /> <b>DESTINO</b></span>
        <span className="map-note note-one">CALLE 26</span>
        <span className="map-note note-two">BOGOTÁ · CO</span>
        <span className="map-compass">N <i>↑</i></span>
      </div>
    </section>
  );
}

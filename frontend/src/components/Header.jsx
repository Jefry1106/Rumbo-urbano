function Status({ mode }) {
  const text = mode === 'gemini' || mode === 'gemini_configured'
    ? 'Servicio disponible'
    : mode === 'demo'
      ? 'Listo para consultas'
      : mode === 'sin conexión'
        ? 'Conexión interrumpida'
        : 'Conectando servicio';
  return <span className={`connection-status ${mode === 'sin conexión' ? 'is-offline' : ''}`}><i />{text}</span>;
}

export default function Header({ mode, view, onReport, onHistory, onNewReport }) {
  return (
    <header className="site-header">
      <a className="wordmark" href="#inicio" onClick={event => { event.preventDefault(); onReport(); }} aria-label="Rumbo Urbano, ir al planificador">
        <span className="wordmark-symbol"><i /><i /><i /></span>
        <span><b>RUMBO</b><small>MOVILIDAD URBANA</small></span>
      </a>
      <nav className="main-nav" aria-label="Navegación principal">
        <button className={view === 'report' ? 'is-current' : ''} onClick={onReport}>Planificador</button>
        <button className={view === 'history' ? 'is-current' : ''} onClick={onHistory}>Mis recorridos</button>
      </nav>
      <div className="header-actions"><button className="new-trip-button" onClick={onNewReport}><b>＋</b> Nueva consulta</button><Status mode={mode} /></div>
    </header>
  );
}

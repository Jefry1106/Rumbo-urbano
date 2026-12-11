import ResultadoAnalisis from './ResultadoAnalisis';

export default function Historial({ reportes, loading, error, onRefresh }) {
  return (
    <section className="history-view">
      <div className="history-toolbar"><div><p className="card-kicker">ARCHIVO PERSONAL</p><h2>Mis recorridos</h2><p>Las solicitudes se conservan en esta instalación de Rumbo Urbano.</p></div><button className="refresh-button" onClick={onRefresh} disabled={loading}>{loading ? 'Actualizando…' : '↻ Actualizar'}</button></div>
      {error && <p className="error-box" role="alert">{error}</p>}
      {loading ? <div className="history-empty">Cargando recorridos…</div> : reportes.length === 0 ? <div className="history-empty"><span>○</span><b>Aún no hay recorridos guardados</b><p>Cuando confirmes una recomendación, aparecerá aquí.</p></div> : (
        <div className="history-list">{[...reportes].reverse().map(report => (
          <details className="history-item" key={report.id}>
            <summary><span className="history-number">{String(report.id).padStart(2, '0')}</span><span className="history-name"><b>{report.subject}</b><small>{report.analysis?.category || 'Movilidad urbana'} · {report.analysis?.priority || 'Media'}</small></span><span className="history-open">VER DETALLE ＋</span></summary>
            <div className="history-detail"><p>{report.description}</p><ResultadoAnalisis result={report}/></div>
          </details>
        ))}</div>
      )}
    </section>
  );
}

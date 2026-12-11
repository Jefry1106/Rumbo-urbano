export default function ReporteForm({ setImagen, coords, onLocation, subject, description, setSubject, setDescription, onSubmit, loading, error, saved }) {
  return (
    <section className="surface-card request-card">
      <div className="card-heading">
        <div className="section-index">01</div>
        <div><p className="card-kicker">TU VIAJE</p><h2>¿A dónde vamos?</h2><p className="card-subtitle">Agrega los detalles que ayudarán a encontrar una ruta adecuada.</p></div>
      </div>
      <form className="trip-form" onSubmit={onSubmit}>
        <label className="field-label">NOMBRE DE LA SOLICITUD
          <input required minLength="3" maxLength="120" disabled={loading || saved} value={subject} onChange={e => setSubject(e.target.value)} placeholder="Ej. Visita al centro de salud" />
        </label>
        <label className="field-label">CUÉNTANOS TU RECORRIDO
          <textarea required minLength="8" maxLength="3000" rows="4" disabled={loading || saved} value={description} onChange={e => setDescription(e.target.value)} placeholder="Desde la Universidad UNIMINUTO hasta el Hospital... Prefiero caminar y evitar escaleras." />
        </label>
        <div className="optional-row">
          <label className="field-label upload-field">IMAGEN DE REFERENCIA <span>OPCIONAL</span>
            <input type="file" accept="image/png,image/jpeg,image/webp" disabled={loading || saved} onChange={e => setImagen(e.target.files?.[0] || null)} />
          </label>
          <button type="button" className={`location-button ${coords ? 'has-location' : ''}`} disabled={loading || saved} onClick={onLocation}>
            <span className="location-glyph">⌖</span><span>{coords ? 'Origen ubicado' : 'Usar mi ubicación'}<small>{coords ? `${coords.latitude.toFixed(4)}, ${coords.longitude.toFixed(4)}` : 'El navegador pedirá permiso'}</small></span>
          </button>
        </div>
        <div className="form-note"><span>i</span><p>Al analizar se registra el caso. La recomendación solo se guarda si la confirmas después.</p></div>
        <button className="submit-trip" disabled={loading || saved}>
          <span>{loading ? 'Consultando opciones…' : saved ? 'Solicitud analizada' : 'Buscar orientación'}</span><b aria-hidden="true">↗</b>
        </button>
        {error && <div className="error-box" role="alert">{error}</div>}
      </form>
    </section>
  );
}

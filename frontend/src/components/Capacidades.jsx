import { useState } from 'react';
import { cargarDocumento, conversar, guardarRecomendacion } from '../services/api';

export function Documentos() {
  const [archivo, setArchivo] = useState(null);
  const [estado, setEstado] = useState('');
  const [busy, setBusy] = useState(false);
  async function indexar(event) {
    event.preventDefault();
    if (!archivo || busy) return;
    setBusy(true);
    try {
      const data = await cargarDocumento(archivo);
      setEstado(`${data.fuente}: ${data.fragmentos} fragmentos listos para consultar.`);
    } catch (error) {
      setEstado(error.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="knowledge-panel">
      <summary><span className="knowledge-icon">＋</span><span><b>Agregar una guía local</b><small>Amplía las fuentes del análisis con documentos PDF, TXT o CSV.</small></span><i>ABRIR</i></summary>
      <form className="knowledge-form" onSubmit={indexar}>
        <label>Selecciona un documento<input type="file" accept=".pdf,.txt,.csv" onChange={event => setArchivo(event.target.files?.[0] || null)} /></label>
        <button type="submit" disabled={!archivo || busy}>{busy ? 'Indexando…' : 'Incorporar fuente'}</button>
        {estado && <p role="status">{estado}</p>}
      </form>
    </details>
  );
}

export function Seguimiento({ result }) {
  const [texto, setTexto] = useState('');
  const [mensajes, setMensajes] = useState([]);
  const [saveStatus, setSaveStatus] = useState('');
  const [chatStatus, setChatStatus] = useState('');
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  if (!result) return null;

  async function guardar() {
    if (!window.confirm('¿Confirmas guardar esta recomendación en el historial?')) return;
    try {
      await guardarRecomendacion(result.id);
      setSaved(true);
      setSaveStatus('Recomendación guardada en el historial.');
    } catch (error) {
      setSaveStatus(error.message);
    }
  }

  async function preguntar(event) {
    event.preventDefault();
    if (!texto.trim() || busy) return;
    const pregunta = texto.trim();
    setBusy(true);
    setChatStatus('');
    try {
      const data = await conversar(result.id, pregunta);
      setMensajes(current => [...current, { rol: 'Tú', texto: pregunta }, { rol: 'Rumbo', texto: data.respuesta }]);
      setTexto('');
    } catch (error) {
      setChatStatus(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="followup-grid">
      <div className="surface-card followup-card">
        <div className="card-heading compact-heading"><div className="section-index">03</div><div><p className="card-kicker">TU DECISIÓN</p><h2>Guarda el recorrido</h2></div></div>
        <p className="followup-description">La recomendación quedará en tu historial para que puedas consultarla después.</p>
        <button className={`save-route ${saved ? 'is-saved' : ''}`} onClick={guardar} disabled={saved}><span>{saved ? '✓' : '＋'}</span>{saved ? 'Guardado en mis recorridos' : 'Confirmar y guardar'}</button>
        {saveStatus && <p className="inline-status" role="status">{saveStatus}</p>}
        <details className="trace-details"><summary>Ver fuentes y pasos del análisis</summary><pre>{JSON.stringify({ traza: result.traza, fuentes: result.fuentes }, null, 2)}</pre></details>
      </div>
      <div className="surface-card conversation-card">
        <div className="card-heading compact-heading"><div className="section-index chat-index">↳</div><div><p className="card-kicker">SEGUIMIENTO</p><h2>Pregunta sobre tu viaje</h2></div></div>
        <div className="conversation-messages">
          {mensajes.length === 0 ? <p className="chat-placeholder">Puedes pedir aclaraciones sobre la recomendación o sus fuentes.</p> : mensajes.map((message, index) => <p className={message.rol === 'Rumbo' ? 'assistant-message' : 'user-message'} key={index}><b>{message.rol}</b>{message.texto}</p>)}
        </div>
        <form className="chat-form" onSubmit={preguntar}><input required maxLength="2000" value={texto} onChange={event => setTexto(event.target.value)} placeholder="Escribe una pregunta…"/><button disabled={busy} aria-label="Enviar pregunta">{busy ? '…' : '↑'}</button></form>
        {chatStatus && <p className="inline-status" role="status">{chatStatus}</p>}
      </div>
    </section>
  );
}

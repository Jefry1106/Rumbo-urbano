export default function ResultadoAnalisis({ result }) {
  const analysis = result?.analysis;
  return (
    <section className={`surface-card answer-card ${analysis ? 'has-answer' : ''}`} aria-live="polite">
      <div className="answer-heading">
        <div><p className="card-kicker">02 / ORIENTACIÓN</p><h2>{analysis ? 'Una ruta posible' : 'Tu orientación aparecerá aquí'}</h2></div>
        {result && <span className="model-tag"><i />Orientación lista</span>}
      </div>
      {analysis ? (
        <>
          <div className="classification-row">
            <span className="class-icon">↗</span>
            <div><small>TIPO DE SOLICITUD</small><b>{analysis.category}</b></div>
            <span className={`priority-tag p-${analysis.priority.toLowerCase()}`}>{analysis.priority}</span>
          </div>
          <div className="answer-summary"><small>RESUMEN</small><p>{analysis.summary}</p></div>
          <div className="route-recommendation">
            <div className="recommendation-mark">↗</div>
            <div><small>RECOMENDACIÓN</small><p>{analysis.recommendation}</p></div>
          </div>
          {analysis.needs_clarification && <div className="notice-box"><b>Falta un dato</b><p>{analysis.clarifying_question}</p></div>}
          {analysis.alternatives?.length > 0 && <div className="alternatives-block"><small>OTRAS ALTERNATIVAS</small><ul>{analysis.alternatives.map((item, i) => <li key={i}>{item}</li>)}</ul></div>}
          {analysis.limitations?.length > 0 && <div className="limits-note"><span>!</span><p>{analysis.limitations.join(' ')}</p></div>}
          {result.warning && <div className="notice-box"><p>{result.warning}</p></div>}
          <div className="answer-foot"><span>Datos orientativos</span><span>Revisa el recorrido antes de salir</span></div>
        </>
      ) : (
        <div className="answer-empty">
          <div className="empty-route"><i /><span /><b /></div>
          <p>Cuando envíes tu solicitud, mostraremos aquí el resumen, la recomendación y los datos que la respaldan.</p>
          <div className="empty-labels"><span>RESUMEN</span><span>RECORRIDO</span><span>FUENTES</span></div>
        </div>
      )}
    </section>
  );
}

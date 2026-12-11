import { useEffect, useState } from 'react';
import { analizarMultimodal, consultarEstado, consultarReportes } from './services/api';
import { Documentos, Seguimiento } from './components/Capacidades';
import Footer from './components/Footer';
import Header from './components/Header';
import Hero from './components/Hero';
import Historial from './components/Historial';
import ReporteForm from './components/ReporteForm';
import ResultadoAnalisis from './components/ResultadoAnalisis';

export default function App() {
  const [imagen, setImagen] = useState(null);
  const [coords, setCoords] = useState(null);
  const [subject, setSubject] = useState('');
  const [description, setDescription] = useState('');
  const [result, setResult] = useState(null);
  const [mode, setMode] = useState('conectando');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [view, setView] = useState('report');
  const [reportes, setReportes] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState('');

  useEffect(() => {
    consultarEstado().then(data => setMode(data.ai_mode)).catch(() => setMode('sin conexión'));
  }, []);

  async function submit(event) {
    event.preventDefault();
    if (loading || result) return;
    setLoading(true);
    setError('');
    try {
      const form = new FormData();
      form.append('subject', subject);
      form.append('description', description);
      if (imagen) form.append('imagen', imagen);
      if (coords) {
        form.append('lat', coords.latitude);
        form.append('lon', coords.longitude);
      }
      const data = await analizarMultimodal(form);
      setResult(data);
      setMode(data.mode);
    } catch (err) {
      setError(err.message === 'Failed to fetch' ? 'No hay conexión con FastAPI.' : err.message);
    } finally {
      setLoading(false);
    }
  }

  function nuevoReporte() {
    if (loading) return;
    setImagen(null);
    setCoords(null);
    setSubject('');
    setDescription('');
    setResult(null);
    setError('');
    setView('report');
  }

  async function abrirHistorial() {
    setView('history');
    setHistoryLoading(true);
    setHistoryError('');
    try {
      setReportes(await consultarReportes());
    } catch (err) {
      setHistoryError(err.message);
    } finally {
      setHistoryLoading(false);
    }
  }

  function capturarUbicacion() {
    if (!navigator.geolocation) {
      setError('Este navegador no permite obtener la ubicación.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      position => {
        setCoords(position.coords);
        setError('');
      },
      locationError => setError(`No se pudo obtener la ubicación: ${locationError.message}`),
      { enableHighAccuracy: true, timeout: 10000 }
    );
  }

  return (
    <div className="urban-app">
      <Header mode={mode} view={view} onReport={() => setView('report')} onHistory={abrirHistorial} onNewReport={nuevoReporte} />
      <main className="page-shell">
        <Hero view={view} />
        {view === 'report' ? (
          <>
            <section className="planner-grid" aria-label="Planificador de recorrido">
              <ReporteForm
                key={result?.id || 'nuevo'}
                setImagen={setImagen}
                coords={coords}
                onLocation={capturarUbicacion}
                subject={subject}
                description={description}
                setSubject={setSubject}
                setDescription={setDescription}
                onSubmit={submit}
                loading={loading}
                error={error}
                saved={Boolean(result)}
              />
              <ResultadoAnalisis result={result} />
            </section>
            <Documentos />
            <Seguimiento key={result?.id} result={result} />
          </>
        ) : (
          <Historial reportes={reportes} loading={historyLoading} error={historyError} onRefresh={abrirHistorial} />
        )}
        <Footer />
      </main>
    </div>
  );
}

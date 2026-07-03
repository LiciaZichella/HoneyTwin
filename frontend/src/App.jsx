import { useState, useEffect } from 'react';

function App() {
  const [incidenti, setIncidenti] = useState([]);
  const [titolo, setTitolo] = useState('');
  const [descrizione, setDescrizione] = useState('');
  const [gravita, setGravita] = useState('media');
  const [categoria, setCategoria] = useState('');

  function caricaIncidenti() {
    fetch('http://localhost:3000/api/incidents')
      .then((res) => res.json())
      .then((dati) => setIncidenti(dati));
  }

  useEffect(() => {
    caricaIncidenti();
  }, []);

  function creaIncidente() {
    fetch('http://localhost:3000/api/incidents', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ titolo, descrizione, gravita, categoria })
    })
      .then((res) => res.json())
      .then(() => {
        setTitolo('');
        setDescrizione('');
        setGravita('media');
        setCategoria('');
        caricaIncidenti();
      });
  }

  return (
    <div>
      <h1>Mini-SOC</h1>

      <h2>Nuovo incidente</h2>
      <input
        placeholder="Titolo"
        value={titolo}
        onChange={(e) => setTitolo(e.target.value)}
      />
      <input
        placeholder="Descrizione"
        value={descrizione}
        onChange={(e) => setDescrizione(e.target.value)}
      />
      <select value={gravita} onChange={(e) => setGravita(e.target.value)}>
        <option value="bassa">bassa</option>
        <option value="media">media</option>
        <option value="alta">alta</option>
        <option value="critica">critica</option>
      </select>
      <input
        placeholder="Categoria"
        value={categoria}
        onChange={(e) => setCategoria(e.target.value)}
      />
      <button onClick={creaIncidente}>Crea</button>

      <h2>Incidenti</h2>
      {incidenti.map((incidente) => (
        <div key={incidente._id}>
          <strong>{incidente.titolo}</strong> — {incidente.gravita} — {incidente.stato}
        </div>
      ))}
    </div>
  );
}

export default App;